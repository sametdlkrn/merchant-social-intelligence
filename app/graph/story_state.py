"""
Story state model (spec sections 10-11).

Gates whether a Graph Story is even allowed to have a headline/hook/
key_insight. Computed purely from graph structure (node/edge counts and
semantic types) — never from social_score. `story_state` tops out at
STORY_FOUND here; the PUBLISHABLE/HIGH_PRIORITY upgrade (which additionally
needs a social_score threshold, per spec section 11) is applied by
app/content/content_generator.py via the existing
app/scoring/publishability.py, and surfaces as the separate
`publishability` field on ContentOutput — both fields exist side by side
in the public output (spec section 27's example).
"""
from __future__ import annotations

from app.insights.evidence_engine import StoryCandidate
from app.schemas.insight import KEY_INSIGHT_ELIGIBLE_TYPES, StoryEdge, StoryState


def compute_story_state(nodes: list[StoryCandidate], edges: list[StoryEdge]) -> StoryState:
    if not nodes:
        return StoryState.NO_DATA

    if len(nodes) < 2:
        return StoryState.INSUFFICIENT_DATA

    meaningful = [n for n in nodes if n.semantic_type in KEY_INSIGHT_ELIGIBLE_TYPES]

    if not meaningful:
        return StoryState.OBSERVATION_ONLY

    if not edges:
        return StoryState.DIAGNOSIS_FOUND

    # STORY_FOUND minimum (spec section 11): 2+ meaningful nodes, 1+ valid
    # edge, at least one diagnosis/strength/weakness/pattern/risk/
    # opportunity node, all backed by evidence (already guaranteed — every
    # candidate that reaches this point has real evidence, see
    # app/insights/evidence_engine.py).
    if len(meaningful) >= 2 and len(edges) >= 1:
        return StoryState.STORY_FOUND

    return StoryState.RELATIONSHIP_FOUND
