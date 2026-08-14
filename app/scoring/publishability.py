"""
Publishability classification (spec section 12).

Config-driven bands over social_score. Heuristic, not a validated model —
see app/config/publishability.yaml for the editable thresholds.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

DEFAULT_BANDS = [
    (49, "SKIP"),
    (64, "LOW_PRIORITY"),
    (79, "PUBLISHABLE"),
    (100, "HIGH_PRIORITY"),
]


@dataclass(frozen=True)
class PublishabilityBands:
    bands: tuple[tuple[float, str], ...]  # (max_score, label), ascending

    def classify(self, score: float) -> str:
        for max_score, label in self.bands:
            if score <= max_score:
                return label
        return self.bands[-1][1]


def load_publishability_bands(path: Path) -> PublishabilityBands:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    raw_bands = data.get("bands") or []
    if not raw_bands:
        return PublishabilityBands(bands=tuple(DEFAULT_BANDS))
    parsed = sorted((float(b["max_score"]), b["label"]) for b in raw_bands)
    return PublishabilityBands(bands=tuple(parsed))


def classify_publishability(score: float, bands: PublishabilityBands) -> str:
    return bands.classify(score)


_DEFAULT_V2_THRESHOLDS = {
    "min_graph_quality_score": 60.0,
    "min_evidence_strength": 40.0,
    "min_story_candidate_score": 45.0,
    "min_novelty_score": 25.0,
}


@dataclass(frozen=True)
class PublishabilityV2Thresholds:
    min_graph_quality_score: float
    min_evidence_strength: float
    min_story_candidate_score: float
    min_novelty_score: float


def load_publishability_v2_thresholds(path: Path) -> PublishabilityV2Thresholds:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    raw = data.get("v2_thresholds", {}) or {}
    merged = {k: float(raw.get(k, v)) for k, v in _DEFAULT_V2_THRESHOLDS.items()}
    return PublishabilityV2Thresholds(**merged)


# Story states that can never be published, regardless of score (spec
# section 21: "story_state >= STORY_FOUND").
_STORY_STATE_ORDER = [
    "NO_DATA",
    "INSUFFICIENT_DATA",
    "OBSERVATION_ONLY",
    "DIAGNOSIS_FOUND",
    "RELATIONSHIP_FOUND",
    "STORY_FOUND",
    "PUBLISHABLE",
    "HIGH_PRIORITY",
]
_MIN_PUBLISHABLE_STATE_INDEX = _STORY_STATE_ORDER.index("STORY_FOUND")


# V5 Publishability Reason Codes (spec section 15) -- replaces V4's plain
# lowercase slugs ("high_evidence_and_story_value" etc.) with a fixed,
# documented enum a downstream renderer/human can switch on reliably.
PUBLISHABILITY_REASON_CODES = (
    "OBSERVATION_ONLY",
    "INSUFFICIENT_EVIDENCE",
    "LOW_STORY_VALUE",
    "LOW_GRAPH_QUALITY",
    "LOW_NOVELTY",
    "DUPLICATE_STORY",
    "NO_PATTERN_OR_CONTRAST",
    "STRONG_STORY_LOW_SOCIAL_SCORE",
    "PUBLISHABLE_STORY",
    "HIGH_PRIORITY_STORY",
    "UNSUPPORTED_CLAIM",
    "SEMANTIC_CONFLICT",
)

_REASON_SUMMARIES: dict[str, str] = {
    "OBSERVATION_ONLY": "Only plain observations were found -- no diagnosis, strength, or weakness to build a story from yet.",
    "INSUFFICIENT_EVIDENCE": "Not enough evidenced signal behind the story yet.",
    "LOW_STORY_VALUE": "The selected story candidate scored too low to be worth publishing.",
    "LOW_GRAPH_QUALITY": "The constructed graph didn't meet the trust/quality bar for publishing.",
    "LOW_NOVELTY": "This story is too similar to recently published stories.",
    "DUPLICATE_STORY": "This exact story (or a close variant) has already been published recently.",
    "NO_PATTERN_OR_CONTRAST": "No real pattern or contrast was available to anchor a stronger story.",
    "STRONG_STORY_LOW_SOCIAL_SCORE": "Strong story candidate, but total social score is below publishable threshold.",
    "PUBLISHABLE_STORY": "Story cleared every threshold and is ready to publish.",
    "HIGH_PRIORITY_STORY": "Story cleared every threshold with a high social score -- a priority candidate.",
    "UNSUPPORTED_CLAIM": "At least one node in the story has no supporting evidence.",
    "SEMANTIC_CONFLICT": "Sources disagree on this dimension (a contradiction was detected) -- held back until resolved.",
}


def describe_publishability_reason(code: str, factors: dict[str, float]) -> dict:
    """
    Spec section 14: the full structured reason object --
    `{"code", "summary", "factors"}`. Public output may keep only `code`
    and `summary` (spec: "Public JSON isterse sadece code ve summary
    taşıyabilir") -- `factors` is for internal/debug use.
    """
    return {"code": code, "summary": _REASON_SUMMARIES.get(code, code), "factors": dict(factors)}


def classify_publishability_v2(
    *,
    story_state_value: str,
    social_score: float,
    graph_quality_score: float,
    evidence_strength: float,
    story_candidate_score: float,
    novelty_score: float,
    unsupported_claims: int,
    contradiction_detected: bool,
    bands: PublishabilityBands,
    thresholds: PublishabilityV2Thresholds,
    has_pattern_or_contrast: bool = False,
) -> tuple[str, str]:
    """
    Publishability V2 (spec sections 14-15, 21-22): social_score alone is
    no longer sufficient. Returns (label, reason_code) where `reason_code`
    is always one of `PUBLISHABILITY_REASON_CODES` -- never a bare "SKIP"
    with no explanation. Pass the returned code to
    `describe_publishability_reason()` for the full `{code, summary,
    factors}` object.
    """
    if unsupported_claims > 0:
        return "SKIP", "UNSUPPORTED_CLAIM"

    if contradiction_detected:
        return "SKIP", "SEMANTIC_CONFLICT"

    state_index = _STORY_STATE_ORDER.index(story_state_value) if story_state_value in _STORY_STATE_ORDER else 0
    if state_index < _MIN_PUBLISHABLE_STATE_INDEX:
        if story_state_value == "OBSERVATION_ONLY":
            return "SKIP", "OBSERVATION_ONLY"
        return "SKIP", "INSUFFICIENT_EVIDENCE"

    if evidence_strength < thresholds.min_evidence_strength:
        return "SKIP", "INSUFFICIENT_EVIDENCE"

    if graph_quality_score < thresholds.min_graph_quality_score:
        return "SKIP", "LOW_GRAPH_QUALITY"

    if story_candidate_score < thresholds.min_story_candidate_score:
        if not has_pattern_or_contrast:
            return "SKIP", "NO_PATTERN_OR_CONTRAST"
        return "SKIP", "LOW_STORY_VALUE"

    if novelty_score < thresholds.min_novelty_score:
        return "SKIP", "LOW_NOVELTY"

    label = classify_publishability(social_score, bands)
    if label == "SKIP":
        return "SKIP", "STRONG_STORY_LOW_SOCIAL_SCORE"

    if novelty_score < 50:
        return label, "DUPLICATE_STORY"
    return label, "HIGH_PRIORITY_STORY" if label == "HIGH_PRIORITY" else "PUBLISHABLE_STORY"
