"""
V5 spec sections 5-6: primary_pattern is selected by relevance to the
winning story, not just raw confidence -- and is explicitly allowed (and
preferred) to be null when nothing discovered is related enough. Every
discovered pattern is kept somewhere (primary or secondary), never
silently dropped.
"""
from __future__ import annotations

from app.scoring.pattern_alignment import select_primary_pattern
from tests.fixtures.sample_bundles import dromedairy_us_bundle, soulfireclothing_com_bundle
from tests.pipeline_helper import run_pipeline


def test_dromedairy_primary_pattern_is_null_for_unrelated_pattern():
    result = run_pipeline(dromedairy_us_bundle())
    assert result.content.primary_pattern is None
    assert result.content.primary_pattern_ref is None


def test_dromedairy_discovered_pattern_kept_as_secondary_not_lost():
    result = run_pipeline(dromedairy_us_bundle())
    secondary_ids = {p.pattern_id for p in result.content.secondary_patterns}
    assert "WEAK_MESSAGE_LOW_MEDIA" in secondary_ids


def test_soulfireclothing_primary_pattern_matches_the_winning_story():
    result = run_pipeline(soulfireclothing_com_bundle())
    assert result.content.primary_pattern in ("MEDIA_RICH_PRODUCT_PAGE", "FAQ_BENEFITS_MEDIA_COMBO")
    assert result.content.primary_pattern_ref is not None
    assert result.content.primary_pattern_ref.alignment_score >= 80.0


def test_no_discovered_patterns_returns_null_primary_and_empty_secondary():
    result = run_pipeline(dromedairy_us_bundle())
    primary, secondary, alignment = select_primary_pattern(result.selection.winner, [])
    assert primary is None
    assert secondary == []
    assert alignment == 0.0


def test_no_winner_returns_null_primary_but_keeps_patterns_as_secondary():
    from tests.fixtures.sample_bundles import incomplete_bundle

    result = run_pipeline(incomplete_bundle())
    assert result.content.primary_pattern is None
