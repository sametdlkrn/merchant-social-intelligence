"""
Spec section 10/29's worked example: a store with only "72 Products" /
"apparel" and nothing else clean enough to diagnose must be
OBSERVATION_ONLY, with headline=null, hook=null, key_insight=null, and
publishability=SKIP.
"""
from __future__ import annotations

from app.schemas.insight import StoryState
from tests.fixtures.sample_bundles import bingeknitting_mx_bundle
from tests.pipeline_helper import run_pipeline


def test_bingeknitting_is_observation_only():
    result = run_pipeline(bingeknitting_mx_bundle())
    assert result.story_state == StoryState.OBSERVATION_ONLY


def test_bingeknitting_has_no_headline_hook_or_key_insight():
    result = run_pipeline(bingeknitting_mx_bundle())
    assert result.sanitized["headline"] is None
    assert result.sanitized["hook"] is None
    assert result.sanitized["key_insight"] is None


def test_bingeknitting_is_never_publishable():
    result = run_pipeline(bingeknitting_mx_bundle())
    assert result.sanitized["publishability"] == "SKIP"


def test_bingeknitting_story_state_in_public_output():
    result = run_pipeline(bingeknitting_mx_bundle())
    assert result.sanitized["story_state"] == "OBSERVATION_ONLY"
