"""
Spec section 20: contradicting claims about the same dimension (e.g.
Doctor says "Strong Product Page", Blueprint implies a weakness on the
same topic) are never silently resolved by deletion — every contradiction
is reported, and only the higher-confidence/better-evidenced side is kept
in the working pool for story construction.
"""
from __future__ import annotations

from app.insights.contradiction_detector import detect_and_resolve
from app.insights.evidence_engine import EvidenceFact, StoryCandidate
from app.schemas.insight import SemanticType
from tests.fixtures.sample_bundles import blueprint_real_insight_bundle
from tests.pipeline_helper import run_pipeline


def _candidate(id_, kind, semantic_type, dimension, confidence, evidence_count=1):
    return StoryCandidate(
        id=id_,
        kind=kind,
        label=id_,
        source="Test",
        semantic_type=semantic_type,
        dimension=dimension,
        confidence=confidence,
        evidence=[EvidenceFact(f"f{i}", True, "Test") for i in range(evidence_count)],
    )


def test_opposite_valence_same_dimension_is_flagged_as_contradiction():
    strong = _candidate("a", "strong_trust_layer", SemanticType.STRENGTH, "trust", 0.6, evidence_count=1)
    weak = _candidate("b", "weak_trust_layer", SemanticType.WEAKNESS, "trust", 0.9, evidence_count=4)
    resolved, contradictions = detect_and_resolve([strong, weak])
    assert len(contradictions) == 1
    assert contradictions[0].dimension == "trust"


def test_loser_is_dropped_from_working_pool_but_contradiction_still_reported():
    strong = _candidate("a", "strong_trust_layer", SemanticType.STRENGTH, "trust", 0.6, evidence_count=1)
    weak = _candidate("b", "weak_trust_layer", SemanticType.WEAKNESS, "trust", 0.9, evidence_count=4)
    resolved, contradictions = detect_and_resolve([strong, weak])
    resolved_ids = {c.id for c in resolved}
    assert "b" in resolved_ids  # higher confidence + evidence side kept
    assert "a" not in resolved_ids
    assert contradictions  # but the contradiction is never silently erased


def test_same_valence_is_not_a_contradiction():
    strong1 = _candidate("a", "strong_trust_layer", SemanticType.STRENGTH, "trust", 0.6)
    strong2 = _candidate("b", "strong_trust_layer", SemanticType.STRENGTH, "trust", 0.9)
    _, contradictions = detect_and_resolve([strong1, strong2])
    assert contradictions == []


def test_no_contradiction_expected_for_clean_regression_fixtures():
    result = run_pipeline(blueprint_real_insight_bundle())
    assert result.sanitized["contradiction_detected"] is False
