"""
Content generation V5 — assembles the final ContentOutput from the WINNING
StoryCandidateGraph (app/graph/story_selector.py picks it out of several
generated candidates), the full candidate pool (for observations/
recommendations), story state, and scoring. This is the orchestration
layer; the actual generation logic for each piece lives in its own module
(app/content/archetype_copy.py for headline/hook -- V4's generic
headline_generator/hook_generator are kept standalone for backward
compatibility but are no longer called from here -- app/graph/story_candidates,
app/graph/story_selector, app/graph/story_state, app/graph/renderer_metadata,
app/scoring/pattern_alignment, app/insights/ranker).
"""
from __future__ import annotations

import hashlib

from app.content.archetype_copy import generate_archetype_copy
from app.insights.evidence_engine import StoryCandidate
from app.insights.semantic_clusters import classify_field_cluster
from app.schemas.insight import (
    ContentOutput,
    DiscoveredPattern,
    GraphStory,
    LayoutHint,
    PatternMatch,
    PrimaryPatternRef,
    Recommendation,
    RenderEdgeMeta,
    SemanticType,
    StoryBeat,
    StoryCluster,
    StoryState,
    StoryTension,
)
from app.schemas.store import NormalizedStore
from app.scoring.pattern_alignment import select_primary_pattern

DEFAULT_RECOMMENDED_FORMAT = {
    "X": "single_graph",
    "LinkedIn": "graph_plus_analysis",
    "Instagram": "carousel",
}

# V4 spec section 20: headline/hook are only produced once a real story has
# been found -- DIAGNOSIS_FOUND and RELATIONSHIP_FOUND no longer qualify
# (V3 allowed RELATIONSHIP_FOUND through; V4 tightens this deliberately,
# see spec section 33's Betty Mae fixture). This default can be overridden
# via `headline_hook_min_states` below if a future round needs to loosen it.
_NO_HEADLINE_HOOK_STATES = {
    StoryState.NO_DATA,
    StoryState.INSUFFICIENT_DATA,
    StoryState.OBSERVATION_ONLY,
    StoryState.DIAGNOSIS_FOUND,
    StoryState.RELATIONSHIP_FOUND,
}
_HEADLINE_HOOK_STATES = {StoryState.STORY_FOUND, StoryState.PUBLISHABLE, StoryState.HIGH_PRIORITY}


def generate_story_fingerprint(
    primary_pattern: str | None,
    key_insight_label: str,
    top_node_kinds: list[str],
    tension_type: str | None,
) -> str:
    """V3's fingerprint -- kept for backward compatibility / the original
    regression tests, but no longer used by the V4 pipeline (see
    generate_story_fingerprint_v2 below, which is what
    app/graph/story_selector.py actually calls)."""
    payload = "|".join(
        [
            primary_pattern or "",
            key_insight_label,
            ",".join(sorted(top_node_kinds)),
            tension_type or "",
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def generate_story_fingerprint_v2(candidate) -> str:
    """
    Story Fingerprint V2 (V4 spec section 7). A candidate's fingerprint is
    built from its full semantic SHAPE, not just its pattern id + node
    kinds:
        semantic node types + edge relations + key insight type +
        evidence clusters + pattern id + contrast type + story structure
    (`candidate` is a app.graph.story_candidates.StoryCandidateGraph;
    typed loosely here to avoid a circular import with story_candidates.py,
    which does not import this module.)
    """
    node_types = sorted({n.semantic_type.value for n in candidate.nodes})
    edge_relations = sorted({e.relation.value for e in candidate.edges})
    key_insight_type = candidate.primary.semantic_type.value

    clusters: set[str] = set()
    for node in candidate.nodes:
        for fact in node.evidence:
            clusters.add(classify_field_cluster(fact.field))
    evidence_clusters = sorted(clusters)

    pattern_id = candidate.discovered_pattern.pattern_id if candidate.discovered_pattern else ""
    contrast_type = candidate.contrast.type if candidate.contrast else ""
    recommendation_type = "recommendation" if any(
        n.semantic_type == SemanticType.RECOMMENDATION for n in candidate.nodes
    ) else ""
    story_structure = f"{candidate.archetype}:{len(candidate.nodes)}n:{len(candidate.edges)}e"

    payload = "|".join(
        [
            "+".join(node_types),
            "+".join(edge_relations),
            key_insight_type,
            "+".join(evidence_clusters),
            pattern_id,
            contrast_type,
            recommendation_type,
            story_structure,
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def generate_content(
    store: NormalizedStore,
    patterns: list[PatternMatch],
    all_candidates: list[StoryCandidate],
    winner,  # app.graph.story_candidates.StoryCandidateGraph | None
    story_state: StoryState,
    tension: StoryTension,
    social_score: float,
    graph_quality_score: float,
    story_candidate_score: float,
    novelty_score: float,
    discovered_patterns: list[DiscoveredPattern],
    publishability: str,
    publishability_reason: str,
    contradiction_detected: bool,
    publishability_reason_detail: dict | None = None,
) -> ContentOutput:
    from app.graph.renderer_metadata import (
        MAX_VISIBLE_EDGES,
        MAX_VISIBLE_NODES,
        build_clusters,
        build_layout_hint,
        build_story_beats,
        build_story_path,
        edge_id,
        render_edge_metadata,
        render_node_metadata,
    )
    from app.graph.story_builder import to_story_nodes  # local import avoids a cycle at module load time

    win_nodes = winner.nodes if winner is not None else []
    win_edges = winner.edges if winner is not None else []

    # V5 spec section 27: renderer complexity guard -- keep the STORY view
    # visually compact even though the underlying candidate pool can carry
    # more raw evidence. Trims to the highest-importance nodes/edges rather
    # than an arbitrary prefix.
    if winner is not None and len(win_nodes) > MAX_VISIBLE_NODES:
        ranked = sorted(win_nodes, key=lambda c: render_node_metadata(winner, c)["importance"], reverse=True)
        keep_ids = {c.id for c in ranked[:MAX_VISIBLE_NODES]}
        win_nodes = [n for n in win_nodes if n.id in keep_ids]
        win_edges = [e for e in win_edges if e.from_ in keep_ids and e.to in keep_ids]
    if winner is not None and len(win_edges) > MAX_VISIBLE_EDGES:
        win_edges = win_edges[:MAX_VISIBLE_EDGES]

    render_meta_by_id = {c.id: render_node_metadata(winner, c) for c in win_nodes} if winner is not None else {}
    nodes = to_story_nodes(win_nodes, render_meta_by_id)

    edges_with_meta = []
    for edge in win_edges:
        edge.id = edge_id(edge)
        edge.render = RenderEdgeMeta(**render_edge_metadata(winner, edge)) if winner is not None else None
        edges_with_meta.append(edge)

    story_path = build_story_path(winner) if winner is not None else []
    story_beats = [StoryBeat(**b) for b in build_story_beats(winner)] if winner is not None else []
    clusters = [StoryCluster(**c) for c in build_clusters(winner)] if winner is not None else []
    layout_hint = LayoutHint(**build_layout_hint(winner))

    # V5 spec sections 4-6: primary_pattern is re-selected for RELEVANCE to
    # the actual winning story, not just highest raw confidence -- and is
    # allowed (preferred) to be None when nothing discovered is related.
    primary_pattern_ref, secondary_patterns, story_pattern_alignment_score = select_primary_pattern(
        winner, discovered_patterns
    )
    if primary_pattern_ref is None and not discovered_patterns and patterns:
        # No V4 multi-evidence pattern was discovered at all -- fall back to
        # the older single-boolean-rule PatternMatch only when it's the sole
        # signal available (keeps pre-V4 stores from losing their only
        # pattern reference).
        primary_pattern = patterns[0].id
    else:
        primary_pattern = primary_pattern_ref["pattern_id"] if primary_pattern_ref else None

    # V4 spec sections 24-26: product_count/category are never forced into
    # the graph just because they exist -- if they didn't earn a spot in
    # the winning candidate's nodes, they stay observations only.
    win_node_ids = {n.id for n in win_nodes}
    observations = [
        c.label
        for c in all_candidates
        if c.semantic_type in (SemanticType.OBSERVED, SemanticType.CATEGORY) and c.id not in win_node_ids
    ]

    recommendations = [
        Recommendation(label=c.label, source=c.source, confidence=c.confidence)
        for c in all_candidates
        if c.semantic_type == SemanticType.RECOMMENDATION
    ]

    key_insight_candidate = winner.primary if winner is not None else None
    archetype = winner.archetype if winner is not None else None
    fingerprint = generate_story_fingerprint_v2(winner) if winner is not None else ""

    if story_state in _NO_HEADLINE_HOOK_STATES:
        headline, hook, copy_evidence_refs = None, None, []
    else:
        copy = generate_archetype_copy(
            archetype=archetype,
            key_insight=key_insight_candidate,
            winner=winner,
            primary_pattern=primary_pattern_ref,
            fingerprint=fingerprint,
        )
        headline, hook, copy_evidence_refs = copy.headline, copy.hook, copy.copy_evidence_refs

    key_insight_label = None
    if key_insight_candidate is not None and key_insight_candidate.semantic_type in (
        SemanticType.DIAGNOSIS,
        SemanticType.STRENGTH,
        SemanticType.WEAKNESS,
        SemanticType.RISK,
        SemanticType.OPPORTUNITY,
        SemanticType.PATTERN,
        SemanticType.INFERENCE,
        SemanticType.DERIVED,
    ):
        key_insight_label = key_insight_candidate.label

    # V5 spec section 34: dedup key is source+field+normalized_value+supports
    # -- the same (source, field, value) fact backing the same node must
    # never appear twice in the public evidence list, even if it was
    # promoted into more than one internal candidate along the way.
    evidence = []
    seen_evidence_keys = set()
    for node in win_nodes:
        for fact in node.evidence:
            normalized_value = str(fact.value).strip().lower() if isinstance(fact.value, str) else fact.value
            evidence_key = (fact.source, fact.field, normalized_value, node.id)
            if evidence_key in seen_evidence_keys:
                continue
            seen_evidence_keys.add(evidence_key)
            evidence.append(fact.to_item(supports=node.id))

    return ContentOutput(
        store=store.domain,
        story_state=story_state,
        story_archetype=archetype,
        social_score=social_score,
        graph_quality_score=graph_quality_score,
        story_candidate_score=story_candidate_score,
        novelty_score=novelty_score,
        headline=headline,
        hook=hook,
        primary_pattern=primary_pattern,
        primary_pattern_ref=PrimaryPatternRef(**primary_pattern_ref) if primary_pattern_ref else None,
        secondary_patterns=secondary_patterns,
        story_pattern_alignment_score=story_pattern_alignment_score,
        story_tension=tension,
        graph_story=GraphStory(
            nodes=nodes, edges=edges_with_meta, story_path=story_path, story_beats=story_beats,
            clusters=clusters, layout_hint=layout_hint,
        ),
        key_insight=key_insight_label,
        patterns=discovered_patterns,
        observations=observations,
        recommendations=recommendations,
        evidence=evidence,
        metadata={"node_count": len(nodes), "edge_count": len(edges_with_meta)},
        publishability=publishability,
        publishability_reason=publishability_reason,
        publishability_reason_detail=publishability_reason_detail or {},
        recommended_format=dict(DEFAULT_RECOMMENDED_FORMAT),
        story_fingerprint=fingerprint,
        contradiction_detected=contradiction_detected,
        copy_evidence_refs=copy_evidence_refs,
    )
