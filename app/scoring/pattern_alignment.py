"""
Story-Pattern Alignment (V5 spec sections 4-6).

V4 picked `primary_pattern` as simply the first/highest-confidence
DiscoveredPattern for the store, with no check that it actually related to
the story that was SELECTED. That let a mismatched pattern id (e.g.
`WEAK_MESSAGE_LOW_MEDIA` discovered on the store) get surfaced as
"primary_pattern" for a completely different winning story (e.g. a
TRUST_GAP contrast) — a semantic-consistency bug this module fixes.

`story_pattern_alignment_score` (0-100) measures how related a discovered
pattern is to the ACTUAL selected story (archetype, key_insight, selected
graph nodes, selected evidence clusters) -- not just how confident the
pattern-discovery rule was in isolation.

`select_primary_pattern` then re-ranks every discovered pattern by a
combined `pattern_selection_score` and only promotes one to `primary_pattern`
if it clears a minimum relevance bar. Below that bar, `primary_pattern` is
`None` -- explicitly preferred over forcing an unrelated pattern onto the
headline (spec section 5: "primary_pattern": null is acceptable and
preferred). Every pattern that isn't chosen as primary is kept, never
silently dropped -- see `secondary_patterns`.
"""
from __future__ import annotations

from app.insights.semantic_clusters import classify_field_cluster
from app.schemas.insight import DiscoveredPattern

# Below this pattern_selection_score (0-100), no discovered pattern is
# related enough to the winning story to be called its "primary_pattern" --
# config-editable in spirit with every other *_score in this project, kept
# as a documented constant here since it's specific to this one decision.
MIN_PRIMARY_PATTERN_SCORE = 35.0


def _winner_evidence_clusters(winner) -> set[str]:
    clusters: set[str] = set()
    for node in winner.nodes:
        for fact in node.evidence:
            clusters.add(classify_field_cluster(fact.field))
    return clusters


def _winner_evidence_fact_keys(winner) -> set[str]:
    keys: set[str] = set()
    for node in winner.nodes:
        for fact in node.evidence:
            keys.add(f"{fact.field}={fact.value!r}")
    return keys


def _cluster_overlap(winner, pattern: DiscoveredPattern) -> float:
    pattern_clusters = set(pattern.semantic_clusters)
    if not pattern_clusters:
        return 0.0
    winner_clusters = _winner_evidence_clusters(winner)
    return len(winner_clusters & pattern_clusters) / len(pattern_clusters)


def _evidence_overlap(winner, pattern: DiscoveredPattern) -> float:
    pattern_facts = set(pattern.supporting_evidence)
    if not pattern_facts:
        return 0.0
    winner_facts = _winner_evidence_fact_keys(winner)
    return len(winner_facts & pattern_facts) / len(pattern_facts)


def _semantic_relevance(winner, pattern: DiscoveredPattern) -> float:
    """
    1.0 when this exact pattern is the one that produced the winning
    candidate (the pattern-derived candidate carries `discovered_pattern`);
    a partial 0.5 when the pattern at least shares a semantic cluster with
    the winning story's evidence; 0.0 otherwise (e.g. a TRUST-cluster story
    winning while only a MESSAGE_CLARITY-only pattern was discovered).
    """
    if winner.discovered_pattern is not None and winner.discovered_pattern.pattern_id == pattern.pattern_id:
        return 1.0
    return 0.5 if _cluster_overlap(winner, pattern) > 0 else 0.0


def compute_story_pattern_alignment(winner, pattern: DiscoveredPattern | None) -> float:
    """0-100. See module docstring."""
    if winner is None or pattern is None:
        return 0.0
    cluster = _cluster_overlap(winner, pattern)
    evidence = _evidence_overlap(winner, pattern)
    semantic = _semantic_relevance(winner, pattern)
    score = 100 * (0.4 * cluster + 0.4 * evidence + 0.2 * semantic)
    return round(max(0.0, min(100.0, score)), 2)


def pattern_selection_score(winner, pattern: DiscoveredPattern) -> float:
    """
    0-100. `confidence + story_alignment + evidence_overlap +
    semantic_relevance + social_value`, normalized (spec section 5) --
    each component is put on a 0-100 scale first, then averaged.
    """
    if winner is None or pattern is None:
        return 0.0
    confidence_component = pattern.confidence * 100
    alignment_component = compute_story_pattern_alignment(winner, pattern)
    evidence_overlap_component = _evidence_overlap(winner, pattern) * 100
    semantic_relevance_component = _semantic_relevance(winner, pattern) * 100
    # "social value" heuristic: more real supporting facts behind a pattern
    # makes it more showable/social -- same spirit as every other *_score in
    # this project (documented heuristic, not a statistical model).
    social_value_component = min(100.0, len(pattern.supporting_evidence) * 20.0)
    total = (
        confidence_component
        + alignment_component
        + evidence_overlap_component
        + semantic_relevance_component
        + social_value_component
    )
    return round(total / 5, 2)


def select_primary_pattern(
    winner, discovered_patterns: list[DiscoveredPattern]
) -> tuple[dict | None, list[DiscoveredPattern], float]:
    """
    Returns (primary_pattern_dict_or_None, secondary_patterns, alignment_score).

    `primary_pattern_dict` is `{"pattern_id", "confidence", "alignment_score"}`
    or `None` when nothing discovered is related enough to the winning story
    (spec section 5 -- explicitly acceptable and preferred over forcing a
    mismatched pattern in). `secondary_patterns` keeps every pattern not
    selected as primary -- discovered patterns are never silently lost
    (spec section 6), even the ones with no direct link to this story.
    """
    if winner is None or not discovered_patterns:
        return None, list(discovered_patterns), 0.0

    scored = sorted(
        (
            (pattern, pattern_selection_score(winner, pattern), compute_story_pattern_alignment(winner, pattern))
            for pattern in discovered_patterns
        ),
        key=lambda t: t[1],
        reverse=True,
    )
    best_pattern, best_score, best_alignment = scored[0]

    if best_score < MIN_PRIMARY_PATTERN_SCORE:
        return None, list(discovered_patterns), 0.0

    secondary = [p for p, _, _ in scored[1:]]
    primary = {
        "pattern_id": best_pattern.pattern_id,
        "confidence": best_pattern.confidence,
        "alignment_score": best_alignment,
    }
    return primary, secondary, best_alignment
