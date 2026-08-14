from app.insights.storedoctor_classifier import classify_aggregate_ratio, classify_single_signal
from app.schemas.insight import SemanticType


def test_high_ratio_classified_as_strength():
    semantic_type, confidence = classify_aggregate_ratio(1.0)
    assert semantic_type == SemanticType.STRENGTH
    assert confidence > 0.5


def test_two_thirds_boundary_is_strength():
    semantic_type, _ = classify_aggregate_ratio(2 / 3)
    assert semantic_type == SemanticType.STRENGTH


def test_single_signal_is_observed_not_strength():
    assert classify_single_signal("has_product_video", True) == SemanticType.OBSERVED


def test_cgawatches_product_page_signals_classified_as_strength():
    from tests.fixtures.sample_bundles import cgawatches_com_bundle
    from tests.pipeline_helper import run_pipeline

    result = run_pipeline(cgawatches_com_bundle())
    node = next(n for n in result.graph_result.nodes if n.kind == "strong_product_page")
    assert node.semantic_type == SemanticType.STRENGTH
