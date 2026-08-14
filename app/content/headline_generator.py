"""
Headline generator V3 - template/deterministic (no LLM, spec section 17).

Gated by story_state: app/content/content_generator.py never calls this
when story_state is NO_DATA / INSUFFICIENT_DATA / OBSERVATION_ONLY. A
headline is only generated once there is a real key insight or contrast.
"""
from __future__ import annotations

from app.insights.evidence_engine import StoryCandidate, effective_valence

_MESSAGING_HINTS = ("message", "messaging", "promise", "clarity")


def _sentence_case(label: str) -> str:
    label = label.strip()
    if not label:
        return label
    return label[0].upper() + label[1:].lower()


def _clean_subject(label: str) -> str:
    text = _sentence_case(label).rstrip(".")
    replacements = {
        "Weak product page": "Product page friction",
        "Weak trust layer": "Trust is still the weak layer",
        "Strong product page": "The product page is doing the work",
        "Strong trust layer": "Trust signals are carrying the story",
        "Clarify product promise": "The product promise needs sharper language",
    }
    return replacements.get(text, text)


def generate_headline(
    key_insight: StoryCandidate | None,
    selected: list[StoryCandidate],
    tension_type: str | None,
    tension_score: float,
) -> str | None:
    if tension_type and tension_score > 0:
        candidates_sorted = sorted(selected, key=effective_valence, reverse=True)
        positive = next((c for c in candidates_sorted if effective_valence(c) > 0), None)
        negative = next((c for c in candidates_sorted if effective_valence(c) < 0), None)

        if positive and negative:
            product_count = next((c for c in selected if c.kind == "product_count"), None)
            if product_count and negative.kind == "weak_trust_layer" and product_count.anomaly_strength >= 0.7:
                count = product_count.evidence[0].value
                return f"{count} products, but trust is the weak link."
            if tension_type == "EXECUTION_VS_MESSAGING" or any(
                hint in negative.label.lower() for hint in _MESSAGING_HINTS
            ):
                return f"{_clean_subject(positive.label)}. One messaging gap."
            return f"{_clean_subject(positive.label)}. {_clean_subject(negative.label)}."

    if key_insight is not None:
        return f"{_clean_subject(key_insight.label)}."

    return None
