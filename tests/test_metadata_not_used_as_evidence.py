"""
Regression test (spec section 6/19): node_count/edge_count/graph metadata
are metadata, never evidence.
"""
from __future__ import annotations

from tests.fixtures.sample_bundles import blueprint_real_insight_bundle, complete_high_integrity_bundle
from tests.pipeline_helper import run_pipeline


def test_node_count_not_in_evidence():
    for bundle in (blueprint_real_insight_bundle(), complete_high_integrity_bundle()):
        sanitized = run_pipeline(bundle).sanitized
        evidence_fields = {e["field"] for e in sanitized["evidence"]}
        assert "node_count" not in evidence_fields
        assert "edge_count" not in evidence_fields
        assert "graph_density" not in evidence_fields


def test_node_count_and_edge_count_are_in_metadata():
    sanitized = run_pipeline(blueprint_real_insight_bundle()).sanitized
    assert "node_count" in sanitized["metadata"]
    assert "edge_count" in sanitized["metadata"]
    assert isinstance(sanitized["metadata"]["node_count"], int)


def test_evidence_items_are_structured_field_value_source_supports():
    sanitized = run_pipeline(blueprint_real_insight_bundle()).sanitized
    for item in sanitized["evidence"]:
        assert {"field", "value", "source", "supports"} == set(item.keys())
