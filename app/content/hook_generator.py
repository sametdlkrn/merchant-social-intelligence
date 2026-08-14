"""
Hook generator V3 — template/deterministic (no LLM this round).

Only produced when there's real semantic tension or a real key insight —
gated by story_state upstream (app/content/content_generator.py), same as
headline_generator.py. Never claims anything the evidence doesn't support.
"""
from __future__ import annotations

from app.insights.evidence_engine import StoryCandidate

_TENSION_HOOKS: dict[str, str] = {
    "TRUST_VS_CONVERSION": "The storefront looks polished, but the trust structure tells another story.",
    "ACTIVITY_VS_FOUNDATION": "A small catalog is pulling in a surprising amount of ad activity.",
    "EXECUTION_VS_MESSAGING": "The storefront execution is strong, but one part of the message still breaks the pattern.",
    "STRONG_VS_WEAK": "One part of the storefront is doing the heavy lifting. Another part isn't keeping up.",
}


def generate_hook(key_insight: StoryCandidate | None, tension_type: str | None, tension_score: float) -> str | None:
    if tension_type and tension_score > 0:
        return _TENSION_HOOKS.get(tension_type, _TENSION_HOOKS["STRONG_VS_WEAK"])

    if key_insight is not None:
        if key_insight.semantic_type.value == "RECOMMENDATION":
            return "There's a specific, evidenced fix waiting here."
        return "The data points to a specific, fixable gap in the storefront experience."

    return None
