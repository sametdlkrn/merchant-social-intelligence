"""
StoreDoctor semantic classification (spec section 3).

StoreDoctor signals are classified differently from Blueprint text:
aggregated, ratio-based diagnoses (e.g. "most policy_trust signals
present/missing") become STRENGTH/WEAKNESS, a single raw boolean signal
fact (e.g. "photo_reviews=true") stays OBSERVED, and a conversion-friction
style diagnosis becomes RISK.
"""
from __future__ import annotations

from app.schemas.insight import SemanticType

STRONG_RATIO_THRESHOLD = 2 / 3
WEAK_RATIO_THRESHOLD = 1 / 3


def classify_aggregate_ratio(ratio: float) -> tuple[SemanticType, float]:
    """
    Classifies an aggregated StoreDoctor signal-group ratio (fraction of
    signals present) into STRENGTH / WEAKNESS, with a confidence that
    scales with how far the ratio sits from the ambiguous middle.
    """
    if ratio >= STRONG_RATIO_THRESHOLD:
        return SemanticType.STRENGTH, round(0.5 + 0.4 * ratio, 2)
    if ratio <= WEAK_RATIO_THRESHOLD:
        return SemanticType.WEAKNESS, round(0.5 + 0.4 * (1 - ratio), 2)
    return SemanticType.UNKNOWN, 0.4


def classify_single_signal(name: str, present: bool | None) -> SemanticType:
    """A single raw signal fact (e.g. `photo_reviews=true`) is an OBSERVED
    fact, not a diagnosis on its own — it only becomes a STRENGTH/WEAKNESS
    once aggregated with its peers (see classify_aggregate_ratio) or when
    it directly names a risk (e.g. a conversion-friction signal)."""
    if name in {"conversion_friction", "checkout_friction"} and present:
        return SemanticType.RISK
    return SemanticType.OBSERVED
