"""
Story Candidate Generation (V4 spec sections 4-5, 16-17).

The old pipeline picked ONE ranked list of nodes and built the story
directly from it. V4 generates several independent, small
StoryCandidateGraph objects -- "if we told this store's story around THIS
claim, what would it look like" -- scores each with
app/scoring/story_candidate_score.py, and only the highest-scoring one
becomes the published Graph Story. This is what lets a genuinely more
interesting, better-evidenced claim (a multi-evidence pattern, a real
contrast) beat a single-signal story even when the single signal ranks
highest in the old per-node priority score.

Every edge here still goes through app/graph/edge_validator.py -- nothing
in this module bypasses the semantic compatibility matrix. NO EVIDENCE ->
NO CLAIM applies to derived nodes too: a DERIVED node is never created
without real, concrete supporting evidence facts.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.graph.edge_compatibility import is_allowed
from app.graph.edge_validator import EdgeValidationTrace, validate_edge
from app.insights.evidence_engine import EvidenceFact, StoryCandidate, humanize_field
from app.insights.evidence_ranker import rank_and_suppress
from app.insights.semantic_clusters import classify_field_cluster
from app.schemas.insight import Contrast, DiscoveredPattern, RelationType, SemanticType, StoryEdge
from app.schemas.store import NormalizedStore

# Node semantic types that can anchor a story on their own (never OBSERVED/
# CATEGORY/CONTEXT/RECOMMENDATION/UNKNOWN -- same eligibility spirit as
# app/insights/ranker.py's KEY_INSIGHT_ELIGIBLE_TYPES).
_ANCHOR_TYPES = {
    SemanticType.DIAGNOSIS,
    SemanticType.STRENGTH,
    SemanticType.WEAKNESS,
    SemanticType.RISK,
    SemanticType.OPPORTUNITY,
    SemanticType.PATTERN,
    SemanticType.INFERENCE,
    SemanticType.DERIVED,
}

# Multi-evidence patterns (app/scoring/pattern_discovery.py) that describe a
# "rich content" style compression rather than a single-cluster diagnosis.
_DERIVED_TRIGGER_PATTERNS = {"MEDIA_RICH_PRODUCT_PAGE", "FAQ_BENEFITS_MEDIA_COMBO"}
_DERIVED_LABEL = "Rich Product Content"

_ARCHETYPE_BY_KIND_PREFIX: dict[str, str] = {
    "weak_trust_layer": "TRUST_GAP",
    "strong_trust_layer": "STRENGTH_PROOF",
    "weak_product_page": "WEAKNESS_DIAGNOSIS",
    "strong_product_page": "STRENGTH_PROOF",
    "possible_conversion_friction": "CONVERSION_GAP",
    "high_ad_activity": "ANOMALY",
    "product_count": "ANOMALY",
}


def _archetype_for_primary(primary: StoryCandidate, has_contrast: bool, has_pattern: bool) -> str:
    if has_contrast:
        return "CONTRAST"
    if primary.semantic_type == SemanticType.RECOMMENDATION:
        return "RECOMMENDATION"
    if primary.semantic_type == SemanticType.RISK:
        return "RISK"
    if primary.semantic_type == SemanticType.OPPORTUNITY:
        return "OPPORTUNITY"
    if primary.semantic_type == SemanticType.DERIVED:
        return "PRODUCT_EXPERIENCE"
    if has_pattern or primary.semantic_type == SemanticType.PATTERN:
        return "PATTERN"
    for prefix, archetype in _ARCHETYPE_BY_KIND_PREFIX.items():
        if primary.kind == prefix or primary.kind.startswith(prefix):
            return archetype
    if primary.semantic_type == SemanticType.WEAKNESS:
        return "WEAKNESS_DIAGNOSIS"
    if primary.semantic_type == SemanticType.STRENGTH:
        return "STRENGTH_PROOF"
    return "PRODUCT_EXPERIENCE"


@dataclass
class StoryCandidateGraph:
    """One self-contained candidate telling of this store's story."""

    key: str  # stable debug id, e.g. "evidence:strong_product_page"
    primary: StoryCandidate
    nodes: list[StoryCandidate]
    edges: list[StoryEdge]
    trace: list[EdgeValidationTrace]
    discovered_pattern: DiscoveredPattern | None
    contrast: Contrast | None
    archetype: str

    @property
    def edge_trace(self) -> list[EdgeValidationTrace]:
        """Alias for `.trace` -- kept for call sites/tests that used the
        V3 GraphStoryResult's `.edge_trace` name."""
        return self.trace


def _node_priority(candidate: StoryCandidate) -> float:
    # Mirrors app/graph/story_builder.py::node_priority_score without
    # importing it, to avoid a cycle (story_builder still exists for
    # standalone unit tests / the physical-graph node ranking primitives).
    return round(
        candidate.anomaly_strength * 0.20
        + candidate.diagnostic_importance * 0.20
        + candidate.contrast_strength * 0.20
        + candidate.pattern_relevance * 0.10
        + candidate.social_relevance * 0.15
        + candidate.confidence * 0.10
        + candidate.evidence_quality * 0.05,
        4,
    )


def _promote_evidence_nodes(parent: StoryCandidate, max_n: int = 2) -> list[StoryCandidate]:
    facts = parent.evidence[:max_n]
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


def _matching_recommendation(primary: StoryCandidate, recommendations: list[StoryCandidate]) -> StoryCandidate | None:
    """
    Same topic-matching rule V3's relationship_engine used: a
    RECOMMENDATION only attaches to a WEAKNESS/DIAGNOSIS on the same
    dimension -- never to a STRENGTH (that's exactly the "Clarify Product
    Promise -> INDICATES -> Strong Product Page" bug this project exists
    to prevent). A recommendation with nothing to attach to stays out of
    every candidate's graph and is only reported via
    ContentOutput.recommendations.
    """
    if primary.semantic_type not in (SemanticType.WEAKNESS, SemanticType.DIAGNOSIS):
        return None
    from app.insights.evidence_engine import infer_topic

    topic = primary.dimension
    for rec in recommendations:
        rec_topic = rec.dimension or infer_topic(rec.label)
        if rec_topic == topic:
            return rec
    return None


def _evidence_support_candidate(
    primary: StoryCandidate, recommendation_candidates: list[StoryCandidate]
) -> StoryCandidateGraph | None:
    promoted = _promote_evidence_nodes(primary)
    nodes = [primary]
    edges: list[StoryEdge] = []
    trace: list[EdgeValidationTrace] = []
    for p in promoted:
        edge, entry = validate_edge(p, RelationType.SUPPORTS, primary, base_confidence=0.85)
        trace.append(entry)
        if edge is not None:
            nodes.append(p)
            edges.append(edge)

    recommendation = _matching_recommendation(primary, recommendation_candidates)
    if recommendation is not None:
        relation = RelationType.REQUIRES_ACTION if primary.semantic_type == SemanticType.WEAKNESS else RelationType.RECOMMENDS
        edge, entry = validate_edge(primary, relation, recommendation, base_confidence=0.8)
        trace.append(entry)
        if edge is not None:
            nodes.append(recommendation)
            edges.append(edge)

    return StoryCandidateGraph(
        key=f"evidence:{primary.id}",
        primary=primary,
        nodes=nodes,
        edges=edges,
        trace=trace,
        discovered_pattern=None,
        contrast=None,
        archetype=_archetype_for_primary(primary, has_contrast=False, has_pattern=False),
    )


def _build_derived_node(
    store: NormalizedStore, patterns: list[DiscoveredPattern]
) -> tuple[StoryCandidate, list[str]] | None:
    relevant = [p for p in patterns if p.pattern_id in _DERIVED_TRIGGER_PATTERNS]
    if not relevant:
        return None
    clusters = {c for p in relevant for c in p.semantic_clusters}
    facts = [
        EvidenceFact(s.name, s.value, "StoreDoctor")
        for s in store.doctor.signals
        if s.present and classify_field_cluster(s.name) in clusters
    ]
    if not facts:
        return None  # NO EVIDENCE -> NO DERIVED NODE
    # No per-cluster cap here -- unlike a single diagnostic candidate's
    # evidence (where 1-2 facts per cluster is enough to make the claim),
    # a DERIVED "Rich Product Content" style node's entire point is
    # compressing several same-cluster facts (gallery + gif + FAQ +
    # benefits are all PRODUCT_MEDIA) into one node. Still capped at 4
    # total facts.
    ranked = rank_and_suppress(facts, confidence=max(p.confidence for p in relevant), max_per_cluster=4, max_total=4)
    evidence = [r.fact for r in ranked]
    derived_from = [f"{f.field}={f.value!r}" for f in evidence]
    best_confidence = max(p.confidence for p in relevant)
    node = StoryCandidate(
        id="derived:rich_product_content",
        kind="derived:rich_product_content",
        label=_DERIVED_LABEL,
        source="PatternDiscovery",
        semantic_type=SemanticType.DERIVED,
        dimension="product_page",
        evidence=evidence,
        anomaly_strength=0.4,
        diagnostic_importance=0.75,
        social_relevance=0.7,
        confidence=best_confidence,
        novelty=0.6,
        derived=True,
        derived_from=derived_from,
    )
    return node, derived_from


def _pattern_derived_candidate(
    store: NormalizedStore, patterns: list[DiscoveredPattern], anchor_candidates: list[StoryCandidate]
) -> StoryCandidateGraph | None:
    built = _build_derived_node(store, patterns)
    if built is None:
        return None
    derived, derived_from = built

    target = next(
        (c for c in anchor_candidates if c.dimension == derived.dimension and c.semantic_type == SemanticType.STRENGTH),
        None,
    )
    nodes = [derived]
    edges: list[StoryEdge] = []
    trace: list[EdgeValidationTrace] = []
    primary = derived

    if target is not None:
        edge, entry = validate_edge(derived, RelationType.SUPPORTS, target, base_confidence=0.85)
        trace.append(entry)
        if edge is not None:
            nodes.append(target)
            edges.append(edge)
            primary = target  # the strength claim, now backed by a compressed evidence node

    matched_pattern = next((p for p in patterns if p.pattern_id in _DERIVED_TRIGGER_PATTERNS), None)
    return StoryCandidateGraph(
        key="pattern:rich_product_content",
        primary=primary,
        nodes=nodes,
        edges=edges,
        trace=trace,
        discovered_pattern=matched_pattern,
        contrast=None,
        archetype=_archetype_for_primary(primary, has_contrast=False, has_pattern=True),
    )


def _catalog_anomaly_candidate(resolved: list[StoryCandidate]) -> StoryCandidateGraph | None:
    """
    V4 spec section 26: `product_count` only belongs in a Graph Story when
    it's genuinely anomalous (very small or very large catalog) or paired
    with a real correlated signal -- never included just because it exists.
    """
    product_count = next((c for c in resolved if c.kind == "product_count"), None)
    if product_count is None or product_count.anomaly_strength < 0.7:
        return None

    ad_activity = next((c for c in resolved if c.kind == "high_ad_activity"), None)
    nodes = [product_count]
    edges: list[StoryEdge] = []
    trace: list[EdgeValidationTrace] = []
    if ad_activity is not None:
        edge, entry = validate_edge(product_count, RelationType.CORRELATES_WITH, ad_activity, base_confidence=0.6)
        trace.append(entry)
        if edge is not None:
            nodes.append(ad_activity)
            edges.append(edge)

    return StoryCandidateGraph(
        key=f"anomaly:{product_count.id}",
        primary=product_count,
        nodes=nodes,
        edges=edges,
        trace=trace,
        discovered_pattern=None,
        contrast=None,
        archetype="ANOMALY",
    )


def _contrast_candidates(resolved: list[StoryCandidate], contrasts: list[Contrast]) -> list[StoryCandidateGraph]:
    from app.insights.evidence_engine import effective_valence

    by_id = {c.id: c for c in resolved}
    out: list[StoryCandidateGraph] = []
    for contrast in contrasts:
        left, right = by_id.get(contrast.left), by_id.get(contrast.right)
        if left is None or right is None:
            continue
        edge, entry = validate_edge(left, RelationType.CONTRASTS_WITH, right, base_confidence=0.9)
        if edge is None:
            continue
        # The gap/risk side of a contrast is usually the more headline-
        # worthy claim ("weak trust layer" is the reveal; "strong product
        # page" is the setup for it) -- same documented heuristic
        # app/insights/ranker.py used pre-V4. Pick whichever side has
        # negative valence as the candidate's primary/key-insight anchor.
        primary = right if effective_valence(right) < 0 <= effective_valence(left) else left
        out.append(
            StoryCandidateGraph(
                key=f"contrast:{left.id}:{right.id}",
                primary=primary,
                nodes=[left, right],
                edges=[edge],
                trace=[entry],
                discovered_pattern=None,
                contrast=contrast,
                archetype="CONTRAST",
            )
        )
    return out


def generate_story_candidates(
    store: NormalizedStore,
    resolved: list[StoryCandidate],
    contrasts: list[Contrast],
    discovered_patterns: list[DiscoveredPattern],
) -> list[StoryCandidateGraph]:
    """
    Builds every reasonably-supported StoryCandidateGraph for this store.
    Never fabricates -- every edge here still passes through
    app/graph/edge_validator.py, and every node still requires real
    evidence (StoryCandidate objects only ever come from
    app/insights/evidence_engine.py or this module's own
    NO-EVIDENCE-guarded derived-node builder).
    """
    anchors = [c for c in resolved if c.semantic_type in _ANCHOR_TYPES]
    top_anchors = sorted(anchors, key=_node_priority, reverse=True)[:4]
    recommendation_candidates = [c for c in resolved if c.semantic_type == SemanticType.RECOMMENDATION]

    candidates: list[StoryCandidateGraph] = []
    for anchor in top_anchors:
        c = _evidence_support_candidate(anchor, recommendation_candidates)
        if c is not None:
            candidates.append(c)

    pattern_candidate = _pattern_derived_candidate(store, discovered_patterns, resolved)
    if pattern_candidate is not None:
        candidates.append(pattern_candidate)

    candidates.extend(_contrast_candidates(resolved, contrasts))

    anomaly_candidate = _catalog_anomaly_candidate(resolved)
    if anomaly_candidate is not None:
        candidates.append(anomaly_candidate)

    return candidates
