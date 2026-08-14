from app.content.headline_generator import generate_headline
from app.schemas.insight import StoryState
from tests.fixtures.sample_bundles import blueprint_real_insight_bundle
from tests.pipeline_helper import run_pipeline

_FORBIDDEN_SUBSTRINGS = ["Available", "notable signals", "A closer look at"]


def test_headline_never_uses_report_style_or_placeholder_language():
    result = run_pipeline(blueprint_real_insight_bundle())
    headline = result.sanitized["headline"]
    assert headline is not None
    for forbidden in _FORBIDDEN_SUBSTRINGS:
        assert forbidden not in headline


def test_headline_uses_contrast_when_tension_present():
    result = run_pipeline(blueprint_real_insight_bundle())
    headline = result.sanitized["headline"]
    assert "trust" in headline.lower()


def test_headline_word_count_is_reasonable():
    result = run_pipeline(blueprint_real_insight_bundle())
    headline = result.sanitized["headline"]
    word_count = len(headline.rstrip(".").split())
    assert 3 <= word_count <= 14  # small tolerance around the 4-12 target


def test_headline_is_none_when_no_signal():
    assert generate_headline(None, [], None, 0.0) is None


def test_bingeknitting_observation_only_has_no_headline():
    from tests.fixtures.sample_bundles import bingeknitting_mx_bundle

    result = run_pipeline(bingeknitting_mx_bundle())
    assert result.story_state == StoryState.OBSERVATION_ONLY
    assert result.sanitized["headline"] is None
