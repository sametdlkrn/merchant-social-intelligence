"""
V5 spec section 20: every StoryEdge carries a deterministic `id` and a
`render` block (importance/animated/emphasis). `animated` is metadata
only this round -- no frontend consumes it yet.
"""
from __future__ import annotations

from tests.fixtures.sample_bundles import cgawatches_com_bundle, dromedairy_us_bundle
from tests.pipeline_helper import run_pipeline


def test_every_edge_has_id_and_render_block():
    result = run_pipeline(cgawatches_com_bundle())
    for edge in result.content.graph_story.edges:
        assert edge.id
        assert edge.render is not None
        assert 0.0 <= edge.render.importance <= 100.0
        assert edge.render.animated is False
        assert edge.render.emphasis in ("normal", "high")


def test_edge_id_is_deterministic_from_from_relation_to():
    from app.graph.renderer_metadata import edge_id
    from app.schemas.insight import RelationType, StoryEdge

    edge = StoryEdge(from_="no_policies", relation=RelationType.SUPPORTS, to="weak_trust_layer")
    assert edge_id(edge) == "e:no_policies:SUPPORTS:weak_trust_layer"


def test_edges_touching_the_primary_node_get_max_importance():
    result = run_pipeline(dromedairy_us_bundle())
    winner = result.selection.winner
    for edge in result.content.graph_story.edges:
        if edge.from_ == winner.primary.id or edge.to == winner.primary.id:
            assert edge.render.importance == 100.0


def test_no_edge_ids_collide_within_one_story():
    result = run_pipeline(cgawatches_com_bundle())
    ids = [e.id for e in result.content.graph_story.edges]
    assert len(ids) == len(set(ids))
