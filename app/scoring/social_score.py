"""
Social score V3 — a HEURISTIC (not a scientific/statistical model).

social_score = sum(component_0_100 * weight) across:
  data_completeness, evidence_strength, semantic_edge_quality,
  key_insight_strength, contrast_strength, story_tension, pattern_strength,
  novelty, social_relevance

Weights are loaded from app/config/social_score.yaml and are validated to
sum to ~1.0 so the final score stays on a 0-100 scale. V3 rewards semantic
quality (edge validity, key-insight strength, contrast) more than V2 did.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from app.graph.edge_validator import EdgeValidationTrace
from app.insights.evidence_engine import StoryCandidate
from app.insights.ranker import key_insight_score
from app.schemas.insight import Contrast, PatternMatch, StoryTension

HEURISTIC_DISCLAIMER = (
    "social_score is a heuristic ranking signal for content prioritization. "
    "It is not a validated statistical or ML model."
)

_DEFAULTS = {
    "data_completeness": 0.08,
    "evidence_strength": 0.15,
    "semantic_edge_quality": 0.15,
    "key_insight_strength": 0.17,
    "contrast_strength": 0.15,
    "story_tension": 0.10,
    "pattern_strength": 0.08,
    "novelty": 0.05,
    "social_relevance": 0.07,
}


@dataclass(frozen=True)
class SocialScoreWeights:
    data_completeness: float
    evidence_strength: float
    semantic_edge_quality: float
    key_insight_strength: float
    contrast_strength: float
    story_tension: float
    pattern_strength: float
    novelty: float
    social_relevance: float

    def as_dict(self) -> dict[str, float]:
        return {k: getattr(self, k) for k in _DEFAULTS}


def load_social_score_weights(path: Path) -> SocialScoreWeights:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    weights = data.get("weights", {})
    parsed = SocialScoreWeights(**{k: float(weights.get(k, v)) for k, v in _DEFAULTS.items()})
    total = sum(parsed.as_dict().values())
    if not (0.98 <= total <= 1.02):
        raise ValueError(f"social_score weights must sum to ~1.0, got {total}")
    return parsed


def _pattern_strength(patterns: list[PatternMatch]) -> float:
    if not patterns:
        return 0.0
    return round(max(p.confidence * p.social_relevance for p in patterns) * 100, 2)


def _evidence_strength(nodes: list[StoryCandidate]) -> float:
    if not nodes:
        return 0.0
    return round((sum(n.evidence_quality for n in nodes) / len(nodes)) * 100, 2)


def _novelty(nodes: list[StoryCandidate]) -> float:
    if not nodes:
        return 0.0
    return round((sum(n.novelty for n in nodes) / len(nodes)) * 100, 2)


def _social_relevance(nodes: list[StoryCandidate]) -> float:
    if not nodes:
        return 0.0
    return round((sum(n.social_relevance for n in nodes) / len(nodes)) * 100, 2)


def _semantic_edge_quality(edge_trace: list[EdgeValidationTrace]) -> float:
    if not edge_trace:
        return 100.0  # nothing attempted, nothing invalid either
    accepted = sum(1 for t in edge_trace if t.status == "ACCEPTED")
    return round((accepted / len(edge_trace)) * 100, 2)


def _key_insight_strength(key_insight_candidate: StoryCandidate | None) -> float:
    if key_insight_candidate is None:
        return 0.0
    return round(key_insight_score(key_insight_candidate) * 100, 2)


def _contrast_strength(contrasts: list[Contrast]) -> float:
    if not contrasts:
        return 0.0
    return round(sum(c.score for c in contrasts) / len(contrasts), 2)


def compute_social_score(
    store,
    patterns: list[PatternMatch],
    selected_nodes: list[StoryCandidate],
    key_insight_candidate: StoryCandidate | None,
    story_tension: StoryTension,
    contrasts: list[Contrast],
    edge_trace: list[EdgeValidationTrace],
    weights: SocialScoreWeights,
) -> float:
    components = {
        "data_completeness": store.data_completeness_score,
        "evidence_strength": _evidence_strength(selected_nodes),
        "semantic_edge_quality": _semantic_edge_quality(edge_trace),
        "key_insight_strength": _key_insight_strength(key_insight_candidate),
        "contrast_strength": _contrast_strength(contrasts),
        "story_tension": story_tension.score,
        "pattern_strength": _pattern_strength(patterns),
        "novelty": _novelty(selected_nodes),
        "social_relevance": _social_relevance(selected_nodes),
    }
    weighted_sum = sum(components[k] * getattr(weights, k) for k in components)
    return round(weighted_sum, 2)
