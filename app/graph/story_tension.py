"""
Story tension V2 — recomputed from semantic contrasts
(app/graph/contrast_engine.py) rather than scanning StoryEdge objects.
This is deliberate: tension is a property of the semantic relationship
between two claims, not an artifact of which edges happened to be drawn.

Heuristic (documented as such): tension is 0 unless contrast_engine found
at least one real, evidenced contrast. We never invent a contrast that
isn't backed by an actual detected pair.
"""
from __future__ import annotations

from app.schemas.insight import Contrast, StoryTension

# Maps a contrast_engine type onto one of the spec's example tension type
# labels. Falls back to STRONG_VS_WEAK for anything not explicitly mapped.
_TENSION_TYPE_BY_CONTRAST_TYPE: dict[str, str] = {
    "GOOD_PRODUCT_PAGE_WEAK_TRUST": "TRUST_VS_CONVERSION",
    "STRONG_REVIEWS_WEAK_CONTACT": "TRUST_VS_CONVERSION",
    "HIGH_CATALOG_LOW_CONVERSION_SIGNAL": "ACTIVITY_VS_FOUNDATION",
    "EXECUTION_VS_MESSAGING": "EXECUTION_VS_MESSAGING",
    "STRONG_VS_WEAK": "STRONG_VS_WEAK",
}


def compute_story_tension(contrasts: list[Contrast]) -> StoryTension:
    if not contrasts:
        return StoryTension(type=None, score=0.0)

    best = max(contrasts, key=lambda c: c.score)
    tension_type = _TENSION_TYPE_BY_CONTRAST_TYPE.get(best.type, "STRONG_VS_WEAK")
    return StoryTension(type=tension_type, score=best.score)
