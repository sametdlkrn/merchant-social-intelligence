"""
General relationship-engine semantics (V3): edges only exist when both
sides have evidence, and only when the (semantic_type, relation,
semantic_type) triple is in the allow-list — see
app/graph/edge_compatibility.py / app/graph/edge_validator.py.
"""
from __future__ import annotations

from app.graph.edge_validator import validate_edge
from app.insights.evidence_engine import EvidenceFact, StoryCandidate
from app.schemas.insight import RelationType, SemanticType
from tests.fixtures.sample_bundles import blueprint_real_insight_bundle
from tests.pipeline_helper import run_pipeline


def test_contrast_edge_between_strong_product_page_and_weak_trust_layer():
    result = run_pipeline(blueprint_real_insight_bundle())
    pairs = {frozenset({e.from_, e.to}) for e in result.graph_result.edges if e.relation == RelationType.CONTRASTS_WITH}
    assert frozenset({"weak_trust_layer", "strong_product_page"}) in pairs


def test_edges_serialize_with_from_relation_to_confidence_reason_keys():
    result = run_pipeline(blueprint_real_insight_bundle())
    assert result.graph_result.edges, "expected at least one semantic edge for the regression fixture"
    dumped = result.graph_result.edges[0].model_dump(by_alias=True)
    assert {"from", "relation", "to", "confidence", "reason"} <= set(dumped.keys())


def test_no_edge_invented_without_evidence_on_both_sides():
    no_evidence_candidate = StoryCandidate(
        id="ghost",
        kind="strong_trust_layer",
        label="Ghost Node",
        source="Test",
        semantic_type=SemanticType.STRENGTH,
        evidence=[],
    )
    weak_product_page = StoryCandidate(
        id="weak_product_page",
        kind="weak_product_page",
        label="Weak Product Page",
        source="Test",
        semantic_type=SemanticType.WEAKNESS,
        evidence=[],
    )
    edge, trace = validate_edge(no_evidence_candidate, RelationType.CONTRASTS_WITH, weak_product_page)
    assert edge is None
    assert trace.status == "REJECTED"


def test_disallowed_type_pair_produces_no_edge():
    a = StoryCandidate(
        id="a", kind="category", label="Apparel", source="Test", semantic_type=SemanticType.CATEGORY,
        evidence=[EvidenceFact("category", "Apparel", "Test")],
    )
    b = StoryCandidate(
        id="b", kind="photo_reviews", label="Photo Reviews", source="Test", semantic_type=SemanticType.OBSERVED,
        evidence=[EvidenceFact("photo_reviews", True, "Test")],
    )
    edge, trace = validate_edge(a, RelationType.CONTRASTS_WITH, b)
    assert edge is None
    assert trace.status == "REJECTED"
