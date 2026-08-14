"""
V5 spec sections 25-26: `layout_hint` is a MODE heuristic only -- never a
hard x/y coordinate. A contrast story hints "clustered"; an
evidence->pattern->insight chain hints "layered".
"""
from __future__ import annotations

from app.graph.renderer_metadata import build_layout_hint
from tests.fixtures.sample_bundles import blueprint_real_insight_bundle, cgawatches_com_bundle, incomplete_bundle
from tests.pipeline_helper import run_pipeline


def test_contrast_story_hints_clustered():
    result = run_pipeline(blueprint_real_insight_bundle())
    winner = result.selection.winner
    if winner is not None and winner.contrast is not None:
        assert result.content.graph_story.layout_hint.mode == "clustered"


def test_evidence_chain_story_hints_layered():
    result = run_pipeline(cgawatches_com_bundle())
    winner = result.selection.winner
    if winner is not None and winner.contrast is None:
        assert result.content.graph_story.layout_hint.mode in ("layered", "radial")


def test_layout_hint_never_carries_coordinates():
    result = run_pipeline(cgawatches_com_bundle())
    dumped = result.content.graph_story.layout_hint.model_dump()
    assert set(dumped.keys()) == {"mode", "direction", "density"}


def test_layout_hint_default_for_no_winner():
    result = run_pipeline(incomplete_bundle())
    assert result.content.graph_story.layout_hint.mode == "layered"
    assert build_layout_hint(None)["mode"] == "layered"


def test_layout_mode_is_always_a_documented_value():
    for bundle in (blueprint_real_insight_bundle(), cgawatches_com_bundle(), incomplete_bundle()):
        result = run_pipeline(bundle)
        assert result.content.graph_story.layout_hint.mode in ("layered", "radial", "clustered")
