"""
Graph quality score (spec section 19). 0-100 heuristic measuring how
trustworthy the constructed Graph Story is — distinct from social_score,
which measures how INTERESTING it is. A story can be interesting but
low-quality (thin evidence, orphan nodes) or vice versa.

Measures: valid-edge ratio (of everything attempted, via the edge
validator's trace), semantic consistency (fraction of nodes with a known,
non-UNKNOWN semantic type), evidence coverage (average evidence quality
across nodes), orphan node ratio (nodes with no edge at all), and applies
a real penalty for detected contradictions and for any node that
(shouldn't, but might) lack evidence.
"""
from __future__ import annotations

from app.graph.edge_validator import EdgeValidationTrace
from app.insights.contradiction_detector import Contradiction
from app.insights.evidence_engine import StoryCandidate
from app.insights.semantic_clusters import classify_field_cluster
from app.schemas.insight import SemanticType, StoryEdge

CONTRADICTION_PENALTY = 15.0
UNSUPPORTED_CLAIM_PENALTY = 25.0

# V4 spec section 23: ideal Graph Story size is a handful of nodes -- too
# thin (1) or too cluttered (8+) both read worse on social, and cluttered
# stories are also the ones most likely to smuggle in low-value/orphan
# evidence. Ideal center kept in sync with
# app/scoring/story_candidate_score.py's visual_graph_quality.
_IDEAL_NODE_COUNT = 3


def _redundancy_score(nodes: list[StoryCandidate]) -> float:
    """1.0 = no duplicated semantic_evidence_cluster across this story's
    evidence facts, lower = the same cluster (e.g. PRODUCT_MEDIA) is being
    repeated by multiple facts rather than compressed/diversified."""
    clusters = [classify_field_cluster(fact.field) for n in nodes for fact in n.evidence]
    if not clusters:
        return 1.0
    unique = len(set(clusters))
    return round(unique / len(clusters), 4)


def _compactness_score(node_count: int) -> float:
    if node_count == 0:
        return 0.0
    return max(0.0, 1.0 - abs(node_count - _IDEAL_NODE_COUNT) / 6.0)


def compute_graph_quality_score(
    nodes: list[StoryCandidate],
    edges: list[StoryEdge],
    edge_trace: list[EdgeValidationTrace],
    contradictions: list[Contradiction],
) -> float:
    if not nodes:
        return 0.0

    if edge_trace:
        accepted = sum(1 for t in edge_trace if t.status == "ACCEPTED")
        valid_edge_ratio = accepted / len(edge_trace)
    else:
        valid_edge_ratio = 1.0  # nothing attempted, nothing invalid either

    semantic_consistency = sum(1 for n in nodes if n.semantic_type != SemanticType.UNKNOWN) / len(nodes)

    evidence_coverage = sum(n.evidence_quality for n in nodes) / len(nodes)

    connected_ids = {e.from_ for e in edges} | {e.to for e in edges}
    orphan_count = sum(1 for n in nodes if n.id not in connected_ids)
    orphan_ratio = orphan_count / len(nodes)

    redundancy_score = _redundancy_score(nodes)
    compactness_score = _compactness_score(len(nodes))

    unsupported_claims = sum(1 for n in nodes if not n.evidence)

    base = 100 * (
        0.22 * valid_edge_ratio
        + 0.18 * semantic_consistency
        + 0.18 * evidence_coverage
        + 0.14 * (1 - orphan_ratio)
        + 0.14 * redundancy_score
        + 0.14 * compactness_score
    )
    penalty = len(contradictions) * CONTRADICTION_PENALTY + unsupported_claims * UNSUPPORTED_CLAIM_PENALTY
    return round(max(0.0, min(100.0, base - penalty)), 2)
