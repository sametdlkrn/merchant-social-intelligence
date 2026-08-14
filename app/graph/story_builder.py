"""
Graph Story V3 node selection + orchestration (spec sections 1, 14, 15).

Ranks candidates by a 7-factor priority score (anomaly strength,
diagnostic importance, contrast, pattern relevance, social relevance,
confidence, evidence quality) and keeps the top 4-7 — same spirit as V2.
What's new: RECOMMENDATION candidates are never ranked into this node
budget directly; app/graph/relationship_engine.py decides whether they can
be validly linked to a selected diagnosis/weakness, and only then do they
enter the graph (spec section 13/22 — a recommendation with nothing to
attach to stays out of the graph, reported only via
ContentOutput.recommendations).

Edge generation itself lives in app/graph/relationship_engine.py; this
module only selects nodes and calls into it.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.graph.edge_validator import EdgeValidationTrace
from app.graph.relationship_engine import build_edges
from app.insights.evidence_engine import StoryCandidate
from app.schemas.insight import Contrast, SemanticType, StoryEdge, StoryNode

MIN_NODES = 4
MAX_NODES = 7

NODE_PRIORITY_WEIGHTS = {
    "anomaly_strength": 0.20,
    "diagnostic_importance": 0.20,
    "contrast_strength": 0.20,
    "pattern_relevance": 0.10,
    "social_relevance": 0.15,
    "confidence": 0.10,
    "evidence_quality": 0.05,
}


def node_priority_score(candidate: StoryCandidate) -> float:
    return round(
        candidate.anomaly_strength * NODE_PRIORITY_WEIGHTS["anomaly_strength"]
        + candidate.diagnostic_importance * NODE_PRIORITY_WEIGHTS["diagnostic_importance"]
        + candidate.contrast_strength * NODE_PRIORITY_WEIGHTS["contrast_strength"]
        + candidate.pattern_relevance * NODE_PRIORITY_WEIGHTS["pattern_relevance"]
        + candidate.social_relevance * NODE_PRIORITY_WEIGHTS["social_relevance"]
        + candidate.confidence * NODE_PRIORITY_WEIGHTS["confidence"]
        + candidate.evidence_quality * NODE_PRIORITY_WEIGHTS["evidence_quality"],
        4,
    )


def select_top_nodes(candidates: list[StoryCandidate]) -> list[StoryCandidate]:
    """
    Selects the graph-eligible nodes (never RECOMMENDATION — see module
    docstring). Candidates must already have contrast_strength annotated
    (app/graph/contrast_engine.py results are consulted upstream). Returns
    fewer than MIN_NODES when there simply isn't enough evidenced signal —
    we never pad with low-value nodes to hit a quota.
    """
    graph_eligible = [c for c in candidates if c.semantic_type != SemanticType.RECOMMENDATION]
    ranked = sorted(graph_eligible, key=node_priority_score, reverse=True)
    return ranked[:MAX_NODES]


@dataclass
class GraphStoryResult:
    nodes: list[StoryCandidate]
    edges: list[StoryEdge]
    recommendations: list[StoryCandidate]
    edge_trace: list[EdgeValidationTrace]


def build_graph_story(candidates: list[StoryCandidate], contrasts: list[Contrast]) -> GraphStoryResult:
    recommendation_candidates = [c for c in candidates if c.semantic_type == SemanticType.RECOMMENDATION]
    selected = select_top_nodes(candidates)

    result = build_edges(selected, recommendation_candidates, contrasts, MAX_NODES)

    all_nodes = selected + result.promoted_nodes + result.linked_recommendations
    return GraphStoryResult(
        nodes=all_nodes,
        edges=result.edges,
        recommendations=recommendation_candidates,
        edge_trace=result.trace,
    )


def to_story_nodes(candidates: list[StoryCandidate], render_meta_by_id: dict[str, dict] | None = None) -> list[StoryNode]:
    render_meta_by_id = render_meta_by_id or {}
    return [
        StoryNode(
            id=c.id,
            label=c.label,
            source=c.source,
            semantic_type=c.semantic_type,
            confidence=c.confidence,
            evidence_refs=[f"{fact.source}.{fact.field}" for fact in c.evidence],
            derived=c.derived,
            derived_from=c.derived_from,
            render=render_meta_by_id.get(c.id),
        )
        for c in candidates
    ]
