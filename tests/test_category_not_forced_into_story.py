"""
V4 spec section 25: `category` should only become a graph node when it's
meaningful for story context/pattern/contrast/benchmark -- otherwise it
stays metadata/observation and must never be force-included just because
it exists.
"""
from __future__ import annotations

from app.schemas.insight import SemanticType
from tests.fixtures.sample_bundles import cgawatches_com_bundle
from tests.pipeline_helper import run_pipeline


def test_category_not_present_as_bare_node_in_winning_story():
    result = run_pipeline(cgawatches_com_bundle())
    winner = result.selection.winner
    if winner is None:
        return
    category_nodes = [n for n in winner.nodes if n.semantic_type == SemanticType.CATEGORY]
    assert category_nodes == []


def test_category_never_anchors_a_story_candidate():
    from app.graph.story_candidates import _ANCHOR_TYPES

    assert SemanticType.CATEGORY not in _ANCHOR_TYPES


def test_category_may_still_appear_in_observations():
    result = run_pipeline(cgawatches_com_bundle())
    # Not asserting it's present (fixture-dependent) -- just that when a
    # CATEGORY candidate exists, it's routed to observations, not fabricated
    # into the graph.
    category_candidates = [c for c in result.resolved if c.semantic_type == SemanticType.CATEGORY]
    if not category_candidates:
        return
    winner = result.selection.winner
    win_ids = {n.id for n in winner.nodes} if winner else set()
    for c in category_candidates:
        if c.id not in win_ids:
            assert c.label in result.content.observations
