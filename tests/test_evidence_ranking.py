from app.insights.evidence_engine import EvidenceFact
from app.insights.evidence_ranker import score_evidence


def test_numeric_field_scores_higher_than_generic_exists_field():
    numeric = score_evidence(EvidenceFact("gallery_image_count", 8, "StoreDoctor"), confidence=0.8)
    generic = score_evidence(EvidenceFact("product_title", True, "StoreDoctor"), confidence=0.8)
    assert numeric.evidence_value_score > generic.evidence_value_score


def test_score_is_bounded_0_100():
    result = score_evidence(EvidenceFact("headline_clarity_score", 0, "StoreDoctor"), confidence=0.9)
    assert 0 <= result.evidence_value_score <= 100


def test_score_has_all_documented_components():
    result = score_evidence(EvidenceFact("has_product_gif", True, "StoreDoctor"), confidence=0.7)
    expected = {
        "diagnostic_power", "specificity", "rarity", "contrast_value",
        "social_readability", "confidence", "non_redundancy",
    }
    assert set(result.components.keys()) == expected


def test_confidence_component_reflects_input_confidence():
    high = score_evidence(EvidenceFact("benefit_count", 8, "StoreDoctor"), confidence=0.95)
    low = score_evidence(EvidenceFact("benefit_count", 8, "StoreDoctor"), confidence=0.3)
    assert high.components["confidence"] > low.components["confidence"]
