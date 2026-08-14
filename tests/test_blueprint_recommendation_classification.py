from app.insights.blueprint_classifier import classify
from app.schemas.insight import SemanticType


def test_imperative_text_classified_as_recommendation():
    result = classify("Clarify product promise")
    assert result.semantic_type == SemanticType.RECOMMENDATION
    assert result.confidence > 0.5


def test_valence_text_classified_as_diagnosis_not_strength_or_weakness():
    result = classify("Weak trust layer")
    assert result.semantic_type == SemanticType.DIAGNOSIS


def test_empty_text_is_unknown():
    result = classify("")
    assert result.semantic_type == SemanticType.UNKNOWN
