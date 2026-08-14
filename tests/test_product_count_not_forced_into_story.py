"""
V4 spec section 26: `product_count` should only enter the Graph Story when
it signals HIGH_CATALOG/LOW_CATALOG/a catalog contrast/pattern/anomaly --
never merely because it exists.
"""
from __future__ import annotations

from app.graph.story_candidates import _catalog_anomaly_candidate
from app.insights.evidence_engine import StoryCandidate
from app.schemas.insight import SemanticType
from tests.fixtures.sample_bundles import cgawatches_com_bundle
from tests.pipeline_helper import run_pipeline


def test_low_anomaly_product_count_produces_no_candidate():
    mild = StoryCandidate(
        id="pc", kind="product_count", label="42 products", source="StoreRadar",
        semantic_type=SemanticType.OBSERVED, evidence=[], confidence=0.8, anomaly_strength=0.3,
    )
    assert _catalog_anomaly_candidate([mild]) is None


def test_high_anomaly_product_count_produces_a_candidate():
    extreme = StoryCandidate(
        id="pc", kind="product_count", label="1 product", source="StoreRadar",
        semantic_type=SemanticType.OBSERVED, evidence=[], confidence=0.8,
        anomaly_strength=0.85,
    )
    result = _catalog_anomaly_candidate([extreme])
    assert result is not None
    assert result.primary is extreme


def test_no_product_count_candidate_when_absent():
    assert _catalog_anomaly_candidate([]) is None


def test_product_count_not_in_winning_story_by_default():
    result = run_pipeline(cgawatches_com_bundle())
    winner = result.selection.winner
    if winner is None:
        return
    product_count_nodes = [n for n in winner.nodes if n.kind == "product_count"]
    for n in product_count_nodes:
        assert n.anomaly_strength >= 0.7
