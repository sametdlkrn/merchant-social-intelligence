"""
Key insight ranker (spec section 7, plus V3 sections 12-13).

An insight can ONLY be drawn from KEY_INSIGHT_ELIGIBLE_TYPES
(DIAGNOSIS/STRENGTH/WEAKNESS/RISK/OPPORTUNITY/PATTERN/INFERENCE) — never
OBSERVED, CATEGORY, CONTEXT, RECOMMENDATION, or UNKNOWN. "72 Products" is
an observation, not an insight; "Clarify Product Promise" is a
recommendation, not a diagnosis (spec's own examples). Candidates outside
the eligible set are never considered here at all.
"""
from __future__ import annotations

from app.insights.evidence_engine import StoryCandidate, effective_valence
from app.schemas.insight import KEY_INSIGHT_ELIGIBLE_TYPES

KEY_INSIGHT_WEIGHTS = {
    "confidence": 0.25,
    "evidence_strength": 0.20,
    "social_relevance": 0.20,
    "novelty": 0.15,
    "contrast_strength": 0.20,
}

# When a candidate is part of a contrast, the gap/risk side of that contrast
# is usually the actual story ("weak trust layer" is the headline-worthy
# reveal; "strong product page" is the setup for it) — see spec's running
# example. Documented heuristic tiebreak, not a hard rule.
_PROBLEM_BONUS = 0.15

# A Blueprint-sourced DIAGNOSIS carries real, merchant-specific curated
# text (e.g. "Weak trust layer") rather than a generic aggregate label
# ("Weak Trust Layer" derived purely from a StoreDoctor signal ratio).
# When both a Doctor-derived and a Blueprint-derived candidate corroborate
# on the same dimension (same direction, not a contradiction -- see
# app/insights/contradiction_detector.py), the Blueprint text is the more
# specific, more publishable voice for the story, so it's preferred for
# key_insight/headline purposes. Doctor's aggregate candidate still enters
# the graph independently (evidence is never discarded) -- this bonus only
# affects which one anchors the narrative. Documented heuristic, not a
# hard rule.
_BLUEPRINT_TEXT_BONUS = 0.12


def key_insight_score(candidate: StoryCandidate) -> float:
    base = (
        candidate.confidence * KEY_INSIGHT_WEIGHTS["confidence"]
        + candidate.evidence_strength * KEY_INSIGHT_WEIGHTS["evidence_strength"]
        + candidate.social_relevance * KEY_INSIGHT_WEIGHTS["social_relevance"]
        + candidate.novelty * KEY_INSIGHT_WEIGHTS["novelty"]
        + candidate.contrast_strength * KEY_INSIGHT_WEIGHTS["contrast_strength"]
    )
    if candidate.contrast_strength > 0 and effective_valence(candidate) < 0:
        base += _PROBLEM_BONUS * candidate.contrast_strength
    if candidate.source == "Blueprint" and candidate.semantic_type.value == "DIAGNOSIS":
        base += _BLUEPRINT_TEXT_BONUS
    return round(base, 4)


def eligible_for_key_insight(candidates: list[StoryCandidate]) -> list[StoryCandidate]:
    return [c for c in candidates if c.semantic_type in KEY_INSIGHT_ELIGIBLE_TYPES]


def pick_key_insight(candidates: list[StoryCandidate]) -> StoryCandidate | None:
    """
    Ranks across the FULL eligible candidate pool (not just the selected
    graph nodes) so a strong diagnosis that didn't quite make the graph's
    top-7 can still anchor the story. Returns None when nothing eligible
    exists (e.g. an observation-only store) — callers must not fabricate a
    key_insight in that case (spec section 12).
    """
    eligible = eligible_for_key_insight(candidates)
    if not eligible:
        return None

    def sort_key(c: StoryCandidate) -> tuple[float, int]:
        type_bonus = 0 if c.semantic_type.value == "OBSERVED" else 1
        return (key_insight_score(c), type_bonus)

    return max(eligible, key=sort_key)
