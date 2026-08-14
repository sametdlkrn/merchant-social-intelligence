"""
V5 spec sections 1-3: canonical graph direction is `graph_story.nodes` +
`graph_story.edges` -- no renderer may guess or invert it. This is the
literal regression fixture from the spec: `{"from": "no_policies",
"relation": "SUPPORTS", "to": "weak_trust_layer"}` must render as
"No Policies -> SUPPORTS -> Weak Trust Layer", never flipped.
"""
from __future__ import annotations

from app.content.markdown_renderer import render_markdown


def _sanitized_for(nodes, edges, **overrides):
    base = {
        "store": "example.com",
        "view_mode": "STORY",
        "story_state": "STORY_FOUND",
        "story_archetype": "TRUST_GAP",
        "social_score": 60.0,
        "graph_quality_score": 80.0,
        "story_candidate_score": 70.0,
        "novelty_score": 90.0,
        "story_pattern_alignment_score": 0.0,
        "headline": "The storefront has a trust gap.",
        "hook": "hook",
        "primary_pattern": None,
        "secondary_patterns": [],
        "story_tension": {"type": None, "score": 0.0},
        "graph_story": {"nodes": nodes, "edges": edges, "story_path": [], "story_beats": [], "clusters": [], "layout_hint": {}},
        "key_insight": "Weak Trust Layer",
        "patterns": [],
        "observations": [],
        "recommendations": [],
        "evidence": [],
        "metadata": {"node_count": len(nodes), "edge_count": len(edges)},
        "publishability": "PUBLISHABLE",
        "publishability_reason": {"code": "PUBLISHABLE_STORY", "summary": "ok"},
        "recommended_format": {},
        "story_fingerprint": "abc123",
        "contradiction_detected": False,
    }
    base.update(overrides)
    return base


def test_spec_literal_example_renders_in_from_to_order():
    nodes = [
        {"id": "no_policies", "label": "No Policies", "semantic_type": "OBSERVED"},
        {"id": "weak_trust_layer", "label": "Weak Trust Layer", "semantic_type": "WEAKNESS"},
    ]
    edges = [{"from": "no_policies", "relation": "SUPPORTS", "to": "weak_trust_layer"}]
    md = render_markdown(_sanitized_for(nodes, edges))
    assert "No Policies\n   ↓ SUPPORTS\nWeak Trust Layer" in md


def test_edge_direction_never_flips_regardless_of_node_list_order():
    # Nodes listed in the OPPOSITE order from the edge's from/to -- the
    # renderer must still print the edge's real direction, not node order.
    nodes = [
        {"id": "weak_trust_layer", "label": "Weak Trust Layer", "semantic_type": "WEAKNESS"},
        {"id": "no_policies", "label": "No Policies", "semantic_type": "OBSERVED"},
    ]
    edges = [{"from": "no_policies", "relation": "SUPPORTS", "to": "weak_trust_layer"}]
    md = render_markdown(_sanitized_for(nodes, edges))
    assert "No Policies\n   ↓ SUPPORTS\nWeak Trust Layer" in md
    assert "Weak Trust Layer\n   ↓ SUPPORTS\nNo Policies" not in md


def test_contrast_edge_direction_preserved():
    nodes = [
        {"id": "strong_product_page", "label": "Strong Product Page", "semantic_type": "STRENGTH"},
        {"id": "weak_trust_layer", "label": "Weak Trust Layer", "semantic_type": "WEAKNESS"},
    ]
    edges = [{"from": "strong_product_page", "relation": "CONTRASTS_WITH", "to": "weak_trust_layer"}]
    md = render_markdown(_sanitized_for(nodes, edges))
    assert "Strong Product Page\n   ↓ CONTRASTS WITH\nWeak Trust Layer" in md
