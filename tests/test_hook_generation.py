from app.content.hook_generator import generate_hook
from app.insights.evidence_engine import EvidenceFact, StoryCandidate
from app.schemas.insight import SemanticType
from tests.fixtures.sample_bundles import bingeknitting_mx_bundle, blueprint_real_insight_bundle
from tests.pipeline_helper import run_pipeline


def _candidate(kind, semantic_type=SemanticType.DIAGNOSIS):
    return StoryCandidate(
        id=kind, kind=kind, label=kind, source="Test", semantic_type=semantic_type,
        evidence=[EvidenceFact("x", True, "Test")],
    )


def test_hook_is_a_short_sentence_when_tension_present():
    hook = generate_hook(_candidate("weak_trust_layer"), "TRUST_VS_CONVERSION", 80.0)
    assert isinstance(hook, str) and hook
    assert 1 <= hook.count(".") <= 2


def test_hook_is_none_with_no_tension_and_no_insight():
    assert generate_hook(None, None, 0.0) is None


def test_hook_varies_by_tension_type():
    trust = generate_hook(_candidate("weak_trust_layer"), "TRUST_VS_CONVERSION", 80.0)
    activity = generate_hook(_candidate("high_ad_activity", SemanticType.OBSERVED), "ACTIVITY_VS_FOUNDATION", 70.0)
    assert trust != activity


def test_blueprint_regression_fixture_has_a_hook():
    result = run_pipeline(blueprint_real_insight_bundle())
    assert result.sanitized["hook"]


def test_bingeknitting_observation_only_has_no_hook():
    result = run_pipeline(bingeknitting_mx_bundle())
    assert result.sanitized["hook"] is None
