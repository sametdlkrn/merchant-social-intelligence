"""
V5 spec sections 27-30: the versioned renderer contract -- max_visible_nodes/
max_visible_edges complexity guard, view_mode="STORY" this round, and a
`renderer_contract_version` constant so a future frontend can manage
backward compatibility.
"""
from __future__ import annotations

from app.content.renderer_contract import build_renderer_contract
from app.graph.renderer_metadata import MAX_VISIBLE_EDGES, MAX_VISIBLE_NODES
from app.schemas.insight import RENDERER_CONTRACT_VERSION
from tests.fixtures.sample_bundles import cgawatches_com_bundle, dromedairy_us_bundle, incomplete_bundle
from tests.pipeline_helper import run_pipeline


def test_contract_version_is_1_0():
    assert RENDERER_CONTRACT_VERSION == "1.0"


def test_contract_has_the_documented_top_level_shape():
    result = run_pipeline(dromedairy_us_bundle())
    contract = build_renderer_contract(result.sanitized)
    expected = {
        "renderer_contract_version", "store", "view_mode", "story_state", "story_archetype",
        "headline", "hook", "graph_story", "key_insight", "primary_pattern", "secondary_patterns",
        "scores", "publishability", "story_fingerprint",
    }
    assert set(contract.keys()) == expected
    assert contract["renderer_contract_version"] == "1.0"
    assert contract["view_mode"] == "STORY"


def test_contract_graph_story_has_renderer_fields():
    result = run_pipeline(cgawatches_com_bundle())
    contract = build_renderer_contract(result.sanitized)
    graph_story = contract["graph_story"]
    assert set(graph_story.keys()) == {"nodes", "edges", "story_path", "story_beats", "clusters", "layout_hint"}


def test_contract_works_even_with_no_winner():
    result = run_pipeline(incomplete_bundle())
    contract = build_renderer_contract(result.sanitized)
    assert contract["graph_story"]["nodes"] == []
    assert contract["primary_pattern"] is None


def test_complexity_guard_caps_visible_nodes_and_edges():
    result = run_pipeline(cgawatches_com_bundle())
    assert len(result.content.graph_story.nodes) <= MAX_VISIBLE_NODES
    assert len(result.content.graph_story.edges) <= MAX_VISIBLE_EDGES
    assert MAX_VISIBLE_NODES == 7
    assert MAX_VISIBLE_EDGES == 8
