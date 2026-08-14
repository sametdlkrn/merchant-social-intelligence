"""
V4 spec section 8: publishing the exact same story fingerprint again
should be penalized (-30 exact, -20 high similarity, -10 moderate,
config-driven) against the winning candidate's final story_candidate_score.
"""
from __future__ import annotations

from app.graph.novelty_engine import duplicate_story_penalty

_CONFIG = {"exact_duplicate": 30, "high_similarity": 20, "moderate_similarity": 10}


def test_no_penalty_with_empty_history():
    assert duplicate_story_penalty("abc123", [], _CONFIG) == 0


def test_exact_duplicate_penalized_hardest():
    history = [{"fingerprint": "abc123abcdef"}]
    assert duplicate_story_penalty("abc123abcdef", history, _CONFIG) == -30


def test_near_duplicate_penalized_moderately():
    # Same first 8 chars (prefix match) but not an exact match.
    history = [{"fingerprint": "abc12345" + "x" * 8}]
    assert duplicate_story_penalty("abc12345" + "y" * 8, history, _CONFIG) == -10


def test_high_similarity_when_multiple_near_matches():
    history = [{"fingerprint": "abc12345" + "x" * 8}, {"fingerprint": "abc12345" + "z" * 8}]
    assert duplicate_story_penalty("abc12345" + "y" * 8, history, _CONFIG) == -20


def test_unrelated_fingerprint_not_penalized():
    history = [{"fingerprint": "zzzzzzzzzzzzzzzz"}]
    assert duplicate_story_penalty("abc123abcdef", history, _CONFIG) == 0


def test_config_driven_penalty_values_respected():
    custom = {"exact_duplicate": 99}
    history = [{"fingerprint": "abc123abcdef"}]
    assert duplicate_story_penalty("abc123abcdef", history, custom) == -99
