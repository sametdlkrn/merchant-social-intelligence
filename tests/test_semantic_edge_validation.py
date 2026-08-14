"""
Direct unit coverage of app/graph/edge_validator.py + edge_compatibility.py
— the closed-world allow-list that makes the reported bug class
structurally impossible (spec sections 5-6).
"""
from __future__ import annotations

from app.graph.edge_compatibility import EXPLICITLY_INVALID_EXAMPLES, is_allowed
from app.graph.edge_validator import validate_edge
from app.insights.evidence_engine import EvidenceFact, StoryCandidate
from app.schemas.insight import RelationType, SemanticType


def _candidate(id_, semantic_type, has_evidence=True):
    return StoryCandidate(
        id=id_,
        kind=id_,
        label=id_,
        source="Test",
        semantic_type=semantic_type,
        evidence=[EvidenceFact("f", True, "Test")] if has_evidence else [],
    )


def test_every_explicitly_invalid_example_is_rejected_by_the_matrix():
    for source_type, relation, target_type in EXPLICITLY_INVALID_EXAMPLES:
        assert not is_allowed(source_type, relation, target_type)


def test_valid_triple_is_accepted():
    weakness = _candidate("weak_product_page", SemanticType.WEAKNESS)
    rec = _candidate("recommendation:x", SemanticType.RECOMMENDATION)
    edge, trace = validate_edge(weakness, RelationType.REQUIRES_ACTION, rec)
    assert edge is not None
    assert trace.status == "ACCEPTED"


def test_recommendation_can_never_be_the_source_of_indicates():
    rec = _candidate("recommendation:x", SemanticType.RECOMMENDATION)
    strength = _candidate("strong_product_page", SemanticType.STRENGTH)
    edge, trace = validate_edge(rec, RelationType.INDICATES, strength)
    assert edge is None
    assert trace.status == "REJECTED"
    assert "cannot" in trace.reason


def test_edge_rejected_without_evidence_even_if_types_are_compatible():
    weakness = _candidate("weak_product_page", SemanticType.WEAKNESS, has_evidence=False)
    rec = _candidate("recommendation:x", SemanticType.RECOMMENDATION)
    edge, trace = validate_edge(weakness, RelationType.REQUIRES_ACTION, rec)
    assert edge is None
    assert "evidence" in trace.reason
