"""
Evidence Ranking Engine (V4 spec section 1-3).

Not every piece of evidence is equally worth putting in a Graph Story.
`product_title exists` is almost never interesting; `gallery_image_count =
8` or `headline_clarity_score = 0` usually is. This module scores each
individual EvidenceFact 0-100 so evidence_engine.py can pick the
best-informed subset instead of "whatever came first in the dict."

Deterministic, rule-based (no ML), per project-wide constraint.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.insights.evidence_engine import EvidenceFact
from app.insights.semantic_clusters import classify_field_cluster

# Field-name substrings that name a nearly-universal presence check (almost
# every store has a title, a headline, a domain, a category) -- these carry
# very little diagnostic power on their own, even when "present".
_LOW_VALUE_FIELD_HINTS = ("title", "domain", "category", "headline_present", "name")

# Field-name substrings that name a concrete, numeric, or meaningfully-
# absent signal -- these are the ones a real diagnosis is usually built
# from.
_HIGH_VALUE_FIELD_HINTS = (
    "count", "score", "gallery", "video", "gif", "faq", "benefit",
    "clarity", "review", "rating", "policy", "refund", "cta", "chat",
)

WEIGHTS = {
    "diagnostic_power": 0.25,
    "specificity": 0.15,
    "rarity": 0.15,
    "contrast_value": 0.15,
    "social_readability": 0.15,
    "confidence": 0.10,
    "non_redundancy": 0.05,
}


@dataclass(frozen=True)
class EvidenceScore:
    fact: EvidenceFact
    cluster: str
    evidence_value_score: float
    components: dict[str, float]


def _diagnostic_power(field: str, value: object) -> float:
    lowered = field.lower()
    if any(hint in lowered for hint in _LOW_VALUE_FIELD_HINTS) and not any(
        hint in lowered for hint in _HIGH_VALUE_FIELD_HINTS
    ):
        return 20.0
    if any(hint in lowered for hint in _HIGH_VALUE_FIELD_HINTS):
        return 85.0
    return 50.0


def _specificity(value: object) -> float:
    # A concrete number ("8", "0") is more specific than a bare boolean.
    if isinstance(value, bool):
        return 45.0
    if isinstance(value, (int, float)):
        return 85.0
    if isinstance(value, str) and value:
        return 55.0
    return 30.0


def _rarity(value: object) -> float:
    # Absence (False / 0) is usually the rarer, more story-worthy state --
    # most storefronts clear the bar on basic checklist items, so a miss
    # stands out more than a hit.
    is_absent = value is False or value == 0
    return 75.0 if is_absent else 45.0


def _social_readability(field: str, value: object) -> float:
    # A concrete count reads well in a headline ("8 Gallery Images");
    # an abstract boolean flag usually doesn't.
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return 80.0
    lowered = field.lower()
    if any(hint in lowered for hint in _HIGH_VALUE_FIELD_HINTS):
        return 60.0
    return 35.0


def score_evidence(
    fact: EvidenceFact,
    *,
    confidence: float = 0.7,
    contrast_value: float = 0.0,
    is_first_in_cluster: bool = True,
) -> EvidenceScore:
    """
    `confidence` (0-1) is the owning candidate's confidence.
    `contrast_value` (0-1) is set by the caller when this fact is known to
    feed a real detected contrast (0 otherwise -- never guessed).
    `is_first_in_cluster` drives `non_redundancy`: the 2nd+ evidence fact
    from the same semantic_evidence_cluster in one candidate scores lower
    here so redundant "same claim, different words" facts don't crowd out
    a fact from a different cluster (see evidence_engine.py's suppression).
    """
    cluster = classify_field_cluster(fact.field)
    components = {
        "diagnostic_power": _diagnostic_power(fact.field, fact.value),
        "specificity": _specificity(fact.value),
        "rarity": _rarity(fact.value),
        "contrast_value": contrast_value * 100.0,
        "social_readability": _social_readability(fact.field, fact.value),
        "confidence": confidence * 100.0,
        "non_redundancy": 100.0 if is_first_in_cluster else 30.0,
    }
    score = sum(components[k] * WEIGHTS[k] for k in WEIGHTS)
    return EvidenceScore(fact=fact, cluster=cluster, evidence_value_score=round(score, 2), components=components)


def rank_and_suppress(
    facts: list[EvidenceFact],
    *,
    confidence: float = 0.7,
    max_per_cluster: int = 2,
    max_total: int = 4,
) -> list[EvidenceScore]:
    """
    Scores every fact, then greedily keeps the highest-scoring facts while
    capping how many come from the same semantic_evidence_cluster (V4
    spec section 3's redundant-evidence suppression) and how many total
    are kept (never more than `max_total`).
    """
    # First pass: score assuming "first in cluster" so ranking reflects
    # each fact's own merit, not just insertion order.
    prelim = [score_evidence(f, confidence=confidence, is_first_in_cluster=True) for f in facts]
    prelim.sort(key=lambda s: s.evidence_value_score, reverse=True)

    kept: list[EvidenceScore] = []
    per_cluster_count: dict[str, int] = {}
    for candidate in prelim:
        count_so_far = per_cluster_count.get(candidate.cluster, 0)
        if count_so_far >= max_per_cluster:
            continue
        if len(kept) >= max_total:
            break
        if count_so_far > 0:
            # Re-score with the redundancy penalty now that we know this
            # is not the first pick from this cluster.
            candidate = score_evidence(candidate.fact, confidence=confidence, is_first_in_cluster=False)
        kept.append(candidate)
        per_cluster_count[candidate.cluster] = count_so_far + 1

    kept.sort(key=lambda s: s.evidence_value_score, reverse=True)
    return kept
