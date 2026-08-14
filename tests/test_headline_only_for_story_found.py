"""
V4 spec section 20 + 33 (Betty Mae regression): headline/hook are only
produced for STORY_FOUND/PUBLISHABLE/HIGH_PRIORITY. Every earlier state
(including the tightened RELATIONSHIP_FOUND) must default to
headline=None, hook=None -- never a fabricated "Strong product page."
"""
from __future__ import annotations

from app.content.content_generator import _HEADLINE_HOOK_STATES, _NO_HEADLINE_HOOK_STATES
from app.schemas.insight import StoryState
from tests.fixtures.sample_bundles import bettymaewrote_com_bundle, incomplete_bundle
from tests.pipeline_helper import run_pipeline


def test_no_headline_hook_states_cover_up_through_relationship_found():
    assert _NO_HEADLINE_HOOK_STATES == {
        StoryState.NO_DATA,
        StoryState.INSUFFICIENT_DATA,
        StoryState.OBSERVATION_ONLY,
        StoryState.DIAGNOSIS_FOUND,
        StoryState.RELATIONSHIP_FOUND,
    }


def test_headline_hook_states_are_story_found_and_above():
    assert _HEADLINE_HOOK_STATES == {
        StoryState.STORY_FOUND,
        StoryState.PUBLISHABLE,
        StoryState.HIGH_PRIORITY,
    }


def test_betty_mae_never_gets_a_fabricated_headline():
    result = run_pipeline(bettymaewrote_com_bundle())
    if result.story_state in (StoryState.STORY_FOUND, StoryState.PUBLISHABLE, StoryState.HIGH_PRIORITY):
        return  # if a genuinely stronger story was found this round, headline is allowed
    assert result.content.headline is None
    assert result.content.hook is None


def test_empty_store_has_no_headline_or_hook():
    result = run_pipeline(incomplete_bundle())
    assert result.content.headline is None
    assert result.content.hook is None
