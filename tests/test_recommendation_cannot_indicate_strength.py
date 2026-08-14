"""
The exact failure example from the V3 spec: a RECOMMENDATION must never be
linked as "RECOMMENDATION -> INDICATES -> STRENGTH" (or any relation that
implies it diagnosed the strength). Regression fixture: cgawatches.com.
"""
from __future__ import annotations

from app.graph.edge_compatibility import is_allowed
from app.schemas.insight import RelationType, SemanticType
from tests.fixtures.sample_bundles import cgawatches_com_bundle
from tests.pipeline_helper import run_pipeline


def test_recommendation_indicates_strength_is_not_in_the_compatibility_matrix():
    assert not is_allowed(SemanticType.RECOMMENDATION, RelationType.INDICATES, SemanticType.STRENGTH)


def test_cgawatches_never_produces_recommendation_indicates_strong_product_page():
    result = run_pipeline(cgawatches_com_bundle())
    for edge in result.graph_result.edges:
        if edge.relation == RelationType.INDICATES:
            assert not (edge.from_.startswith("recommendation:") and edge.to == "strong_product_page")


def test_cgawatches_recommendation_stays_out_of_graph_when_no_weakness_to_attach_to():
    result = run_pipeline(cgawatches_com_bundle())
    node_ids = {n.id for n in result.graph_result.nodes}
    assert not any(nid.startswith("recommendation:") for nid in node_ids)
    # ... but it's still reported, just not fabricated into the graph.
    assert any("clarify product promise" in r.label.lower() for r in result.content.recommendations)
