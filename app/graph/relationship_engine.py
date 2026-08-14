"""
Relationship engine V3 (spec section 4/6) — generates every semantic edge
in a Graph Story. This is the ONLY place StoryEdge objects are created;
every attempted edge goes through app/graph/edge_validator.py, which
checks it against the central compatibility matrix
(app/graph/edge_compatibility.py) before it's allowed to exist. Rejected
attempts are never silently dropped — they come back in the returned
trace with a `reason` (spec section 26's structured debug output).

This replaces V2's flat `(kind_a, kind_b) -> relation` lookup table: there
is no longer any rule that fires regardless of the target's semantic type
(the old "any pattern: kind -> INDICATES -> anything" fallback is gone —
that class of unguarded rule is exactly what let
"Clarify Product Promise -> INDICATES -> Strong Product Page" happen).
"""
from __future__ import annotations

from dataclasses import dataclass

from app.graph.edge_validator import EdgeValidationTrace, validate_edge
from app.insights.evidence_engine import StoryCandidate, humanize_field, infer_topic
from app.schemas.insight import Contrast, RelationType, SemanticType, StoryEdge

_DIAGNOSIS_LIKE = {SemanticType.DIAGNOSIS, SemanticType.STRENGTH, SemanticType.WEAKNESS}


@dataclass
class RelationshipResult:
    edges: list[StoryEdge]
    promoted_nodes: list[StoryCandidate]
    linked_recommendations: list[StoryCandidate]
    trace: list[EdgeValidationTrace]


def _promote_evidence_nodes(parent: StoryCandidate, budget: int) -> list[StoryCandidate]:
    if budget <= 0 or parent.semantic_type not in _DIAGNOSIS_LIKE:
        return []
    facts = parent.evidence[: max(0, min(2, budget))]
    return [
        StoryCandidate(
            id=f"{parent.id}:evidence:{fact.field}",
            kind=f"evidence:{fact.field}",
            label=humanize_field(fact.field, fact.value),
            source=fact.source,
            semantic_type=SemanticType.OBSERVED,
            evidence=[fact],
            confidence=1.0,
        )
        for fact in facts
    ]


def _link_recommendations(
    selected: list[StoryCandidate], recommendation_candidates: list[StoryCandidate], budget: int
) -> tuple[list[StoryCandidate], list[StoryEdge], list[EdgeValidationTrace]]:
    linked_nodes: list[StoryCandidate] = []
    edges: list[StoryEdge] = []
    trace: list[EdgeValidationTrace] = []

    for rec in recommendation_candidates:
        topic = rec.dimension or infer_topic(rec.label)
        target = next(
            (
                c
                for c in selected
                if c.semantic_type in (SemanticType.WEAKNESS, SemanticType.DIAGNOSIS)
                and (c.dimension == topic or (topic and infer_topic(c.label) == topic))
            ),
            None,
        )
        if target is None or budget <= 0:
            # No evidenced weakness/diagnosis to attach this recommendation
            # to (or no room left) — it stays OUT of the graph and is only
            # reported via ContentOutput.recommendations (spec section 22).
            continue

        relation = RelationType.REQUIRES_ACTION if target.semantic_type == SemanticType.WEAKNESS else RelationType.RECOMMENDS
        edge, entry = validate_edge(target, relation, rec)
        trace.append(entry)
        if edge is not None:
            linked_nodes.append(rec)
            edges.append(edge)
            budget -= 1

    return linked_nodes, edges, trace


def build_edges(
    selected: list[StoryCandidate],
    recommendation_candidates: list[StoryCandidate],
    contrasts: list[Contrast],
    max_total_nodes: int,
) -> RelationshipResult:
    edges: list[StoryEdge] = []
    trace: list[EdgeValidationTrace] = []
    by_id = {c.id: c for c in selected}

    # 1. Contrast edges among selected nodes only (contrast_engine already
    #    scored these across the full candidate pool).
    for contrast in contrasts:
        left, right = by_id.get(contrast.left), by_id.get(contrast.right)
        if left is None or right is None:
            continue
        edge, entry = validate_edge(left, RelationType.CONTRASTS_WITH, right, base_confidence=0.9)
        trace.append(entry)
        if edge is not None:
            edges.append(edge)

    # 2. MAY_CAUSE: weak_trust_layer -> possible_conversion_friction.
    weak_trust = next((c for c in selected if c.kind == "weak_trust_layer"), None)
    friction = next((c for c in selected if c.kind == "possible_conversion_friction"), None)
    if weak_trust and friction:
        edge, entry = validate_edge(weak_trust, RelationType.MAY_CAUSE, friction)
        trace.append(entry)
        if edge is not None:
            edges.append(edge)

    # 3. CORRELATES_WITH: product_count <-> high_ad_activity.
    product_count = next((c for c in selected if c.kind == "product_count"), None)
    ad_activity = next((c for c in selected if c.kind == "high_ad_activity"), None)
    if product_count and ad_activity:
        edge, entry = validate_edge(product_count, RelationType.CORRELATES_WITH, ad_activity, base_confidence=0.6)
        trace.append(entry)
        if edge is not None:
            edges.append(edge)

    # 4. Promote up to 2 supporting-evidence nodes per DIAGNOSIS/STRENGTH/
    #    WEAKNESS node, budget-permitting.
    promoted_nodes: list[StoryCandidate] = []
    budget = max_total_nodes - len(selected)
    for parent in selected:
        if budget <= 0:
            break
        for promoted in _promote_evidence_nodes(parent, budget):
            if budget <= 0:
                break
            edge, entry = validate_edge(promoted, RelationType.SUPPORTS, parent, base_confidence=0.85)
            trace.append(entry)
            if edge is not None:
                promoted_nodes.append(promoted)
                edges.append(edge)
                budget -= 1

    # 5. Link recommendations to a same-topic weakness/diagnosis, if room.
    remaining_budget = max_total_nodes - len(selected) - len(promoted_nodes)
    linked_recs, rec_edges, rec_trace = _link_recommendations(selected, recommendation_candidates, remaining_budget)
    edges.extend(rec_edges)
    trace.extend(rec_trace)

    return RelationshipResult(edges=edges, promoted_nodes=promoted_nodes, linked_recommendations=linked_recs, trace=trace)
