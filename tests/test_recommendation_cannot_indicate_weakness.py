"""
Companion to test_recommendation_cannot_indicate_strength.py: a
RECOMMENDATION is also never allowed to directly "INDICATE" a WEAKNESS —
the correct direction is WEAKNESS -> REQUIRES_ACTION -> RECOMMENDATION
(regression fixture: acmebabyco.com).
"""
from __future__ import annotations

from app.graph.edge_compatibility import is_allowed
from app.schemas.insight import RelationType, SemanticType
from tests.fixtures.sample_bundles import acmebabyco_com_bundle
from tests.pipeline_helper import run_pipeline


def test_recommendation_indicates_weakness_is_not_in_the_compatibility_matrix():
    assert not is_allowed(SemanticType.RECOMMENDATION, RelationType.INDICATES, SemanticType.WEAKNESS)


def test_acmebabyco_never_has_recommendation_indicates_weak_product_page():
    result = run_pipeline(acmebabyco_com_bundle())
    for edge in result.graph_result.edges:
        if edge.relation == RelationType.INDICATES:
            assert not (edge.from_.startswith("recommendation:") and edge.to == "weak_product_page")
