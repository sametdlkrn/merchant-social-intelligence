from app.scoring.graph_quality import compute_graph_quality_score
from tests.fixtures.sample_bundles import bingeknitting_mx_bundle, blueprint_real_insight_bundle
from tests.pipeline_helper import run_pipeline


def test_graph_quality_score_is_bounded_0_100():
    result = run_pipeline(blueprint_real_insight_bundle())
    assert 0 <= result.graph_quality_score <= 100


def test_no_nodes_means_zero_quality():
    assert compute_graph_quality_score([], [], [], []) == 0.0


def test_contradiction_penalizes_graph_quality():
    result = run_pipeline(blueprint_real_insight_bundle())
    penalized = compute_graph_quality_score(
        result.graph_result.nodes,
        result.graph_result.edges,
        result.graph_result.edge_trace,
        contradictions=["fake"] * 2,
    )
    unpenalized = compute_graph_quality_score(
        result.graph_result.nodes, result.graph_result.edges, result.graph_result.edge_trace, contradictions=[]
    )
    assert penalized < unpenalized


def test_observation_only_store_still_produces_a_score_without_crashing():
    result = run_pipeline(bingeknitting_mx_bundle())
    assert 0 <= result.graph_quality_score <= 100
