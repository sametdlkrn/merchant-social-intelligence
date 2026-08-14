"""
V5 spec sections 16-19: every StoryNode carries a `render` block --
group/importance/depth/compact_label/value_label/emphasis -- purely
presentational, never a substitute for `semantic_type`, and never an x/y
coordinate or hard-coded color.
"""
from __future__ import annotations

from app.graph.renderer_metadata import render_depth_for, render_group_for
from tests.fixtures.sample_bundles import cgawatches_com_bundle, dromedairy_us_bundle
from tests.pipeline_helper import run_pipeline


def test_every_node_has_a_render_block():
    result = run_pipeline(cgawatches_com_bundle())
    for node in result.content.graph_story.nodes:
        assert node.render is not None
        assert node.render.group in (
            "STORE", "OBSERVATION", "EVIDENCE", "STRENGTH", "WEAKNESS", "PATTERN",
            "RISK", "OPPORTUNITY", "RECOMMENDATION", "CONTEXT",
        )
        assert 0.0 <= node.render.importance <= 100.0
        assert node.render.depth >= 0
        assert node.render.compact_label


def test_no_x_y_coordinate_or_color_on_render_metadata():
    result = run_pipeline(cgawatches_com_bundle())
    for node in result.content.graph_story.nodes:
        dumped = node.render.model_dump()
        assert "x" not in dumped and "y" not in dumped
        assert "color" not in dumped


def test_derived_node_grouped_as_evidence_with_high_importance():
    result = run_pipeline(cgawatches_com_bundle())
    derived = next((n for n in result.content.graph_story.nodes if n.derived), None)
    assert derived is not None
    assert derived.render.group == "EVIDENCE"
    assert derived.render.importance >= 80.0


def test_primary_node_gets_max_importance():
    result = run_pipeline(dromedairy_us_bundle())
    winner = result.selection.winner
    primary_node = next(n for n in result.content.graph_story.nodes if n.id == winner.primary.id)
    assert primary_node.render.importance == 100.0


def test_group_and_depth_helpers_never_crash_on_all_semantic_types():
    import app.schemas.insight as insight_schema
    from app.insights.evidence_engine import StoryCandidate

    for semantic_type in insight_schema.SemanticType:
        candidate = StoryCandidate(id="x", kind="x", label="X", source="Test", semantic_type=semantic_type)
        assert isinstance(render_group_for(candidate), str)
        assert isinstance(render_depth_for(candidate), int)
