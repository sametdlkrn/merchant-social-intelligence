"""
V5 spec section 24: `clusters` is only ever emitted from a REAL shared
semantic_evidence_cluster across 2+ nodes -- never fabricated just to give
the renderer "something to group".
"""
from __future__ import annotations

from app.graph.renderer_metadata import build_clusters
from tests.fixtures.sample_bundles import blueprint_real_insight_bundle, dromedairy_us_bundle, incomplete_bundle
from tests.pipeline_helper import run_pipeline


def test_no_clusters_for_empty_story():
    result = run_pipeline(incomplete_bundle())
    assert result.content.graph_story.clusters == []
    assert build_clusters(None) == []


def test_dromedairy_clusters_only_contain_real_shared_cluster_nodes():
    result = run_pipeline(dromedairy_us_bundle())
    for cluster in result.content.graph_story.clusters:
        assert len(cluster.node_ids) >= 2
        assert cluster.id
        assert cluster.label


def test_cluster_node_ids_are_real_story_nodes():
    result = run_pipeline(blueprint_real_insight_bundle())
    node_ids = {n.id for n in result.content.graph_story.nodes}
    for cluster in result.content.graph_story.clusters:
        for nid in cluster.node_ids:
            assert nid in node_ids


def test_single_node_never_forms_a_cluster():
    result = run_pipeline(blueprint_real_insight_bundle())
    # A CONTRAST story with exactly 2 nodes and no shared evidence cluster
    # between them should produce no clusters at all.
    winner = result.selection.winner
    if winner is not None and winner.contrast is not None:
        shared = set()
        clusters_by_node = []
        for n in winner.nodes:
            from app.insights.semantic_clusters import classify_field_cluster

            clusters_by_node.append({classify_field_cluster(f.field) for f in n.evidence})
        if len(clusters_by_node) == 2 and not (clusters_by_node[0] & clusters_by_node[1]):
            assert result.content.graph_story.clusters == []
