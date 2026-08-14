"""
V5 spec sections 7-9: the PATTERN archetype's copy engine must build a
headline from the real pattern/evidence, never the old generic "Strong
product page." -- CGA Watches / Soulfire Clothing regression (spec
sections 9, 31).
"""
from __future__ import annotations

from tests.fixtures.sample_bundles import soulfireclothing_com_bundle
from tests.pipeline_helper import run_pipeline


def test_soulfireclothing_headline_is_not_the_old_generic_strength_line():
    result = run_pipeline(soulfireclothing_com_bundle())
    assert result.story_state.value == "STORY_FOUND"
    assert result.content.headline is not None
    assert result.content.headline.strip().rstrip(".").lower() != "strong product page"


def test_soulfireclothing_headline_reflects_the_pattern_signal():
    result = run_pipeline(soulfireclothing_com_bundle())
    headline = result.content.headline.lower()
    # Built from real evidence facts (gallery_image_count=23, benefit_count=12)
    # or the pattern label itself -- never a bare, uninvestigated claim.
    assert any(token in headline for token in ("image", "benefit", "content-rich", "content rich"))


def test_soulfireclothing_hook_is_evidence_grounded_not_generic():
    result = run_pipeline(soulfireclothing_com_bundle())
    hook = result.content.hook.lower()
    assert "fixable gap" not in hook
    assert "weak" not in hook and "gap" not in hook


def test_pattern_copy_is_deterministic_across_reruns():
    r1 = run_pipeline(soulfireclothing_com_bundle())
    r2 = run_pipeline(soulfireclothing_com_bundle())
    assert r1.content.headline == r2.content.headline
    assert r1.content.hook == r2.content.hook
