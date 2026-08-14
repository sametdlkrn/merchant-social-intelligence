"""
V4 spec section 23-24: nodes with no meaningful graph relationship
(product_count, category, etc. that never earned an edge) should not
pollute the published Graph Story -- they stay in observations, and
graph_quality_score penalizes orphan nodes when they do slip through.
"""
from __future__ import annotations

from app.insights.evidence_engine import StoryCandidate
from app.schemas.insight import SemanticType
from app.scoring.graph_quality import compute_graph_quality_score
from tests.fixtures.sample_bundles import cgawatches_com_bundle
from tests.pipeline_helper import run_pipeline


def test_winning_story_has_no_disconnected_nodes():
    result = run_pipeline(cgawatches_com_bundle())
    winner = result.selection.winner
    assert winner is not None
    if len(winner.nodes) <= 1:
        return  # a single-node story has nothing to be orphaned from
    connected_ids = {e.from_ for e in winner.edges} | {e.to for e in winner.edges}
    orphans = [n for n in winner.nodes if n.id not in connected_ids]
    assert orphans == []


def test_graph_quality_penalizes_orphan_nodes():
    connected = StoryCandidate(
        id="a", kind="strength", label="Strong Product Page", source="StoreDoctor",
        semantic_type=SemanticType.STRENGTH, evidence=[], confidence=0.9,
    )
    orphan = StoryCandidate(
        id="b", kind="observed", label="Product count exists", source="StoreRadar",
        semantic_type=SemanticType.OBSERVED, evidence=[], confidence=0.9,
    )
    score_without_orphan = compute_graph_quality_score([connected], [], [], [])
    score_with_orphan = compute_graph_quality_score([connected, orphan], [], [], [])
    assert score_with_orphan <= score_without_orphan
