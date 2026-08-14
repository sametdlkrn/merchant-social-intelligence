"""
V5 spec section 21: `story_path` is the ordered NARRATION path (evidence ->
derived -> insight -> ...), not the whole graph and not an arbitrary list.
"""
from __future__ import annotations

from app.graph.renderer_metadata import build_story_path
from tests.fixtures.sample_bundles import cgawatches_com_bundle, dromedairy_us_bundle, incomplete_bundle
from tests.pipeline_helper import run_pipeline


def test_story_path_contains_every_node_exactly_once():
    result = run_pipeline(cgawatches_com_bundle())
    path = result.content.graph_story.story_path
    node_ids = {n.id for n in result.content.graph_story.nodes}
    assert set(path) == node_ids
    assert len(path) == len(set(path))


def test_story_path_orders_evidence_before_the_insight_it_supports():
    result = run_pipeline(dromedairy_us_bundle())
    path = result.content.graph_story.story_path
    winner = result.selection.winner
    evidence_ids = [n.id for n in winner.nodes if n.kind.startswith("evidence:")]
    if evidence_ids:
        primary_index = path.index(winner.primary.id)
        for eid in evidence_ids:
            assert path.index(eid) < primary_index


def test_empty_story_has_empty_path():
    result = run_pipeline(incomplete_bundle())
    assert result.content.graph_story.story_path == []


def test_build_story_path_returns_empty_list_for_none_winner():
    assert build_story_path(None) == []
