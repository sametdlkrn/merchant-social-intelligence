"""
V5 spec section 4: `story_pattern_alignment_score` (0-100) measures how
related a discovered pattern actually is to the SELECTED winning story --
not just the pattern's own confidence in isolation.
"""
from __future__ import annotations

from tests.fixtures.sample_bundles import (
    cgawatches_com_bundle,
    dromedairy_us_bundle,
    soulfireclothing_com_bundle,
)
from tests.pipeline_helper import run_pipeline


def test_alignment_is_bounded_0_100():
    for bundle in (cgawatches_com_bundle(), dromedairy_us_bundle(), soulfireclothing_com_bundle()):
        result = run_pipeline(bundle)
        assert 0.0 <= result.content.story_pattern_alignment_score <= 100.0


def test_matching_pattern_scores_high_alignment():
    # soulfireclothing's winning story IS the MEDIA_RICH_PRODUCT_PAGE
    # pattern-derived candidate -- alignment should be high.
    result = run_pipeline(soulfireclothing_com_bundle())
    assert result.content.story_pattern_alignment_score >= 80.0


def test_unrelated_pattern_scores_low_alignment():
    # dromedairy's winning story is trust-anchored; the only discovered
    # pattern (WEAK_MESSAGE_LOW_MEDIA) is about PRODUCT_MEDIA/MESSAGE_CLARITY
    # -- semantically unrelated to TRUST -- so alignment must be low.
    result = run_pipeline(dromedairy_us_bundle())
    assert result.content.story_pattern_alignment_score < 35.0


def test_zero_alignment_reported_as_zero_not_missing():
    result = run_pipeline(dromedairy_us_bundle())
    # story_pattern_alignment_score is always present/numeric, never null,
    # even when primary_pattern itself is None.
    assert isinstance(result.content.story_pattern_alignment_score, float)
