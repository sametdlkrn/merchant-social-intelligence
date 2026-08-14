"""
V4 spec section 2: low-priority evidence (product_title exists, category
exists, domain exists, ...) must never outrank a strong diagnostic
feature (numeric anomaly, meaningful binary absence, ...) just because it
happened to come first in a dict.
"""
from __future__ import annotations

from app.insights.evidence_engine import EvidenceFact
from app.insights.evidence_ranker import rank_and_suppress, score_evidence


def test_product_title_exists_scores_below_gallery_image_count():
    title = score_evidence(EvidenceFact("product_title", True, "StoreDoctor"), confidence=0.8)
    gallery = score_evidence(EvidenceFact("gallery_image_count", 8, "StoreDoctor"), confidence=0.8)
    assert title.evidence_value_score < gallery.evidence_value_score


def test_ranking_prefers_strong_signal_even_when_listed_first():
    facts = [
        EvidenceFact("product_title", True, "StoreDoctor"),
        EvidenceFact("product_headline", True, "StoreDoctor"),
        EvidenceFact("domain", "example.com", "StoreDoctor"),
        EvidenceFact("gallery_image_count", 8, "StoreDoctor"),
    ]
    ranked = rank_and_suppress(facts, confidence=0.8, max_per_cluster=4, max_total=1)
    assert ranked[0].fact.field == "gallery_image_count"


def test_cgawatches_derived_node_never_led_by_generic_fields():
    from tests.fixtures.sample_bundles import cgawatches_com_bundle
    from tests.pipeline_helper import run_pipeline

    result = run_pipeline(cgawatches_com_bundle())
    winner = result.selection.winner
    assert winner is not None
    all_evidence_fields = {f.field for n in winner.nodes for f in n.evidence}
    assert "product_title" not in all_evidence_fields
