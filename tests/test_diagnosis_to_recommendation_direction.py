"""
The core semantic-direction fix (V3 spec's motivating example): a
recommendation is not a diagnosis. The correct edge direction is
WEAKNESS/DIAGNOSIS -> REQUIRES_ACTION/RECOMMENDS -> RECOMMENDATION, never
the reverse and never RECOMMENDATION -> INDICATES -> anything.

Regression fixture: acmebabyco.com ("Clarify product promise" as a
recommendation attached to an evidenced "Weak Product Page").
"""
from __future__ import annotations

from app.schemas.insight import RelationType
from tests.fixtures.sample_bundles import acmebabyco_com_bundle
from tests.pipeline_helper import run_pipeline


def test_weak_product_page_requires_action_clarify_product_promise():
    result = run_pipeline(acmebabyco_com_bundle())
    edges = result.graph_result.edges
    match = [
        e for e in edges
        if e.relation == RelationType.REQUIRES_ACTION
        and e.from_ == "weak_product_page"
        and e.to.startswith("recommendation:")
    ]
    assert match, f"expected Weak Product Page -> REQUIRES_ACTION -> a recommendation, got edges: {edges}"


def test_recommendation_node_is_present_and_labeled_clarify_product_promise():
    result = run_pipeline(acmebabyco_com_bundle())
    rec_nodes = [n for n in result.graph_result.nodes if n.id.startswith("recommendation:")]
    assert rec_nodes
    assert any("clarify product promise" in n.label.lower() for n in rec_nodes)


def test_no_edge_ever_originates_from_a_recommendation_node():
    result = run_pipeline(acmebabyco_com_bundle())
    for edge in result.graph_result.edges:
        assert not edge.from_.startswith("recommendation:"), (
            f"a RECOMMENDATION must never be the source of a semantic edge: {edge}"
        )
