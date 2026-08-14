"""
V4 spec section 21-22: Publishability V2 must be explainable -- every
classification carries a machine-readable `publishability_reason` code,
never a bare "SKIP" with no explanation.

V5 upgrades the reason codes from lowercase slugs to the fixed
PUBLISHABILITY_REASON_CODES enum (spec section 15) -- this file is updated
to match; see tests/test_publishability_reason_v2.py for the new
structured {code, summary, factors} object this round adds on top.
"""
from __future__ import annotations

from app.scoring.publishability import (
    PUBLISHABILITY_REASON_CODES,
    PublishabilityV2Thresholds,
    classify_publishability_v2,
    load_publishability_bands,
)
from tests.fixtures.sample_bundles import bettymaewrote_com_bundle, cgawatches_com_bundle, incomplete_bundle
from tests.pipeline_helper import CONFIG_ROOT, run_pipeline


def test_every_pipeline_run_has_a_known_reason_code():
    for bundle in (bettymaewrote_com_bundle(), cgawatches_com_bundle(), incomplete_bundle()):
        result = run_pipeline(bundle)
        assert result.publishability_reason in PUBLISHABILITY_REASON_CODES
        assert result.content.publishability_reason == result.publishability_reason


def test_unsupported_claims_always_skip_with_reason():
    bands = load_publishability_bands(CONFIG_ROOT / "publishability.yaml")
    thresholds = PublishabilityV2Thresholds(
        min_graph_quality_score=0, min_evidence_strength=0, min_story_candidate_score=0, min_novelty_score=0
    )
    label, reason = classify_publishability_v2(
        story_state_value="STORY_FOUND", social_score=90, graph_quality_score=90,
        evidence_strength=90, story_candidate_score=90, novelty_score=90,
        unsupported_claims=1, contradiction_detected=False, bands=bands, thresholds=thresholds,
    )
    assert label == "SKIP"
    assert reason == "UNSUPPORTED_CLAIM"


def test_observation_only_state_skips_with_reason():
    bands = load_publishability_bands(CONFIG_ROOT / "publishability.yaml")
    thresholds = PublishabilityV2Thresholds(
        min_graph_quality_score=0, min_evidence_strength=0, min_story_candidate_score=0, min_novelty_score=0
    )
    label, reason = classify_publishability_v2(
        story_state_value="OBSERVATION_ONLY", social_score=50, graph_quality_score=50,
        evidence_strength=50, story_candidate_score=50, novelty_score=50,
        unsupported_claims=0, contradiction_detected=False, bands=bands, thresholds=thresholds,
    )
    assert label == "SKIP"
    assert reason == "OBSERVATION_ONLY"


def test_low_novelty_skips_with_low_novelty_reason():
    bands = load_publishability_bands(CONFIG_ROOT / "publishability.yaml")
    thresholds = PublishabilityV2Thresholds(
        min_graph_quality_score=0, min_evidence_strength=0, min_story_candidate_score=0, min_novelty_score=50
    )
    label, reason = classify_publishability_v2(
        story_state_value="STORY_FOUND", social_score=90, graph_quality_score=90,
        evidence_strength=90, story_candidate_score=90, novelty_score=10,
        unsupported_claims=0, contradiction_detected=False, bands=bands, thresholds=thresholds,
    )
    assert label == "SKIP"
    assert reason == "LOW_NOVELTY"


def test_contradiction_skips_with_semantic_conflict_reason():
    bands = load_publishability_bands(CONFIG_ROOT / "publishability.yaml")
    thresholds = PublishabilityV2Thresholds(
        min_graph_quality_score=0, min_evidence_strength=0, min_story_candidate_score=0, min_novelty_score=0
    )
    label, reason = classify_publishability_v2(
        story_state_value="STORY_FOUND", social_score=90, graph_quality_score=90,
        evidence_strength=90, story_candidate_score=90, novelty_score=90,
        unsupported_claims=0, contradiction_detected=True, bands=bands, thresholds=thresholds,
    )
    assert label == "SKIP"
    assert reason == "SEMANTIC_CONFLICT"
