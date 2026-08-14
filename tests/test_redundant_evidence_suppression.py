"""
V4 spec section 3: evidence that all supports the same
semantic_evidence_cluster should not all pile into one candidate's
evidence list -- max 1-2 per cluster for a plain diagnostic candidate.
"""
from __future__ import annotations

from app.insights.evidence_engine import EvidenceFact
from app.insights.evidence_ranker import rank_and_suppress
from app.insights.semantic_clusters import classify_field_cluster


def test_same_cluster_evidence_capped_per_candidate():
    facts = [
        EvidenceFact("gallery_image_count", 8, "StoreDoctor"),
        EvidenceFact("has_product_gif", True, "StoreDoctor"),
        EvidenceFact("has_product_page_faq", True, "StoreDoctor"),
        EvidenceFact("benefit_count", 8, "StoreDoctor"),
    ]
    # All 4 facts are PRODUCT_MEDIA -- confirm the fixture assumption first.
    assert {classify_field_cluster(f.field) for f in facts} == {"PRODUCT_MEDIA"}

    kept = rank_and_suppress(facts, confidence=0.8, max_per_cluster=2, max_total=4)
    assert len(kept) == 2


def test_mixed_cluster_evidence_not_over_suppressed():
    facts = [
        EvidenceFact("gallery_image_count", 8, "StoreDoctor"),
        EvidenceFact("refund_policy", False, "StoreDoctor"),
        EvidenceFact("headline_clarity_score", 0, "StoreDoctor"),
    ]
    kept = rank_and_suppress(facts, confidence=0.8, max_per_cluster=2, max_total=4)
    # Three different clusters (PRODUCT_MEDIA, TRUST, MESSAGE_CLARITY) -> nothing should be dropped.
    assert len(kept) == 3


def test_acmebabyco_weak_product_page_evidence_stays_diverse_or_capped():
    from tests.fixtures.sample_bundles import acmebabyco_com_bundle
    from tests.pipeline_helper import run_pipeline

    result = run_pipeline(acmebabyco_com_bundle())
    weak_product_page = next(c for c in result.resolved if c.kind == "weak_product_page")
    clusters = [classify_field_cluster(f.field) for f in weak_product_page.evidence]
    for cluster in set(clusters):
        assert clusters.count(cluster) <= 2
