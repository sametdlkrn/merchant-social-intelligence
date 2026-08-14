"""
V5 spec sections 22-23: `story_beats` groups the story into narratable
beats, each with a documented type and real node ids.
"""
from __future__ import annotations

from app.graph.renderer_metadata import _BEAT_TYPES, build_story_beats
from tests.fixtures.sample_bundles import cgawatches_com_bundle, dromedairy_us_bundle, incomplete_bundle
from tests.pipeline_helper import run_pipeline


def test_every_beat_type_is_from_the_documented_set():
    for bundle in (cgawatches_com_bundle(), dromedairy_us_bundle()):
        result = run_pipeline(bundle)
        for beat in result.content.graph_story.story_beats:
            assert beat.type in _BEAT_TYPES


def test_beats_are_ordered_starting_at_1():
    result = run_pipeline(cgawatches_com_bundle())
    beats = result.content.graph_story.story_beats
    orders = [b.order for b in beats]
    assert orders == sorted(orders)
    if beats:
        assert orders[0] == 1


def test_beat_node_ids_are_real_story_nodes():
    result = run_pipeline(dromedairy_us_bundle())
    node_ids = {n.id for n in result.content.graph_story.nodes}
    for beat in result.content.graph_story.story_beats:
        for nid in beat.node_ids:
            assert nid in node_ids


def test_dromedairy_has_an_evidence_reveal_and_insight_reveal_beat():
    result = run_pipeline(dromedairy_us_bundle())
    types = [b.type for b in result.content.graph_story.story_beats]
    assert "EVIDENCE_REVEAL" in types
    assert "INSIGHT_REVEAL" in types


def test_empty_story_has_no_beats():
    result = run_pipeline(incomplete_bundle())
    assert result.content.graph_story.story_beats == []
    assert build_story_beats(None) == []
