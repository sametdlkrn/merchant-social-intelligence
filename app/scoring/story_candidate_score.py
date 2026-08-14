"""
Story Candidate Score (V4 spec section 5).

Scores one app/graph/story_candidates.py::StoryCandidateGraph 0-100 so the
pipeline can pick the single best candidate out of several generated ones.
Config-driven weights (app/config/story_candidate_score.yaml), a
documented heuristic like every other *_score in this project -- not a
statistical model.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from app.graph.novelty_engine import cross_store_novelty, intra_store_novelty
from app.graph.story_candidates import StoryCandidateGraph
from app.insights.evidence_ranker import score_evidence

_DEFAULT_WEIGHTS = {
    "semantic_quality": 0.20,
    "evidence_strength": 0.20,
    "contrast_strength": 0.15,
    "novelty": 0.15,
    "pattern_strength": 0.10,
    "social_readability": 0.10,
    "visual_graph_quality": 0.10,
}


@dataclass(frozen=True)
class StoryCandidateScoreConfig:
    weights: dict[str, float]
    duplicate_penalty: dict[str, int]
    diversity: dict[str, int]


def load_story_candidate_score_config(path: Path) -> StoryCandidateScoreConfig:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    weights = {k: float(data.get("weights", {}).get(k, v)) for k, v in _DEFAULT_WEIGHTS.items()}
    total = sum(weights.values())
    if not (0.98 <= total <= 1.02):
        raise ValueError(f"story_candidate_score weights must sum to ~1.0, got {total}")
    return StoryCandidateScoreConfig(
        weights=weights,
        duplicate_penalty=data.get("duplicate_penalty", {}) or {},
        diversity=data.get("diversity", {}) or {},
    )


def _semantic_quality(candidate: StoryCandidateGraph) -> float:
    if not candidate.trace:
        return 90.0  # a lone node with no attempted edges is still semantically clean, just thin
    accepted = sum(1 for t in candidate.trace if t.status == "ACCEPTED")
    return round((accepted / len(candidate.trace)) * 100, 2)


def _evidence_strength(candidate: StoryCandidateGraph) -> float:
    nodes_with_evidence = [n for n in candidate.nodes if n.evidence]
    if not nodes_with_evidence:
        return 0.0
    return round(sum(n.evidence_quality for n in nodes_with_evidence) / len(nodes_with_evidence) * 100, 2)


def _contrast_strength(candidate: StoryCandidateGraph) -> float:
    return candidate.contrast.score if candidate.contrast else 0.0


def _pattern_strength(candidate: StoryCandidateGraph) -> float:
    return round(candidate.discovered_pattern.confidence * 100, 2) if candidate.discovered_pattern else 0.0


def _social_readability(candidate: StoryCandidateGraph) -> float:
    scores = []
    for node in candidate.nodes:
        for fact in node.evidence:
            scores.append(score_evidence(fact, confidence=node.confidence).components["social_readability"])
    if not scores:
        return 40.0
    return round(sum(scores) / len(scores), 2)


def _visual_graph_quality(candidate: StoryCandidateGraph) -> float:
    node_count = len(candidate.nodes)
    if node_count == 0:
        return 0.0
    # 2-5 nodes reads as a clean, digestible graph story; drifting outside
    # that range (too thin or too cluttered) costs points.
    ideal_center = 3
    return round(max(0.0, 100.0 - abs(node_count - ideal_center) * 15.0), 2)


def score_story_candidate(
    candidate: StoryCandidateGraph,
    *,
    store: str,
    fingerprint: str,
    other_candidate_keys: list[str],
    history: list[dict],
    config: StoryCandidateScoreConfig,
) -> tuple[float, dict[str, float]]:
    intra = intra_store_novelty(candidate.key, other_candidate_keys)
    cross = cross_store_novelty(fingerprint, candidate.archetype, history)
    novelty = round((intra + cross) / 2, 2)

    components = {
        "semantic_quality": _semantic_quality(candidate),
        "evidence_strength": _evidence_strength(candidate),
        "contrast_strength": _contrast_strength(candidate),
        "novelty": novelty,
        "pattern_strength": _pattern_strength(candidate),
        "social_readability": _social_readability(candidate),
        "visual_graph_quality": _visual_graph_quality(candidate),
    }
    weighted = sum(components[k] * config.weights[k] for k in components)
    return round(max(0.0, min(100.0, weighted)), 2), components
