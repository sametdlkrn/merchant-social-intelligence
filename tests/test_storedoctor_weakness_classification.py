from app.insights.storedoctor_classifier import classify_aggregate_ratio
from app.schemas.insight import SemanticType
from tests.fixtures.sample_bundles import acmebabyco_com_bundle
from tests.pipeline_helper import run_pipeline


def test_low_ratio_classified_as_weakness():
    semantic_type, confidence = classify_aggregate_ratio(0.0)
    assert semantic_type == SemanticType.WEAKNESS
    assert confidence > 0.5


def test_one_third_boundary_is_weakness():
    semantic_type, _ = classify_aggregate_ratio(1 / 3)
    assert semantic_type == SemanticType.WEAKNESS


def test_middle_ratio_is_unknown():
    semantic_type, _ = classify_aggregate_ratio(0.5)
    assert semantic_type == SemanticType.UNKNOWN


def test_acmebabyco_product_page_signals_classified_as_weakness():
    result = run_pipeline(acmebabyco_com_bundle())
    node = next(n for n in result.graph_result.nodes if n.kind == "weak_product_page")
    assert node.semantic_type == SemanticType.WEAKNESS
