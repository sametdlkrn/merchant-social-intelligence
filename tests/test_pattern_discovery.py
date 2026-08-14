"""
V4 spec section 13: Pattern Discovery V2 works at the semantic-cluster
level and requires real multi-evidence combinations -- never a single
boolean field check.
"""
from __future__ import annotations

from app.scoring.pattern_discovery import discover_patterns
from app.utils.normalization import normalize_store
from tests.fixtures.sample_bundles import cgawatches_com_bundle, incomplete_bundle


def test_cgawatches_discovers_media_rich_or_faq_combo_pattern():
    store = normalize_store(cgawatches_com_bundle())
    discovered = discover_patterns(store)
    ids = {p.pattern_id for p in discovered}
    assert ids & {"MEDIA_RICH_PRODUCT_PAGE", "FAQ_BENEFITS_MEDIA_COMBO"}


def test_empty_store_discovers_no_patterns():
    store = normalize_store(incomplete_bundle())
    discovered = discover_patterns(store)
    assert discovered == []


def test_every_discovered_pattern_has_supporting_evidence():
    store = normalize_store(cgawatches_com_bundle())
    discovered = discover_patterns(store)
    for pattern in discovered:
        assert pattern.supporting_evidence, f"{pattern.pattern_id} has no supporting evidence"
        assert pattern.semantic_clusters


def test_pattern_ids_are_from_the_documented_set():
    documented = {
        "MEDIA_RICH_PRODUCT_PAGE", "CONTENT_RICH_BUT_MESSAGE_WEAK", "STRONG_PRODUCT_PAGE_LOW_TRUST",
        "HIGH_CATALOG_LOW_PRODUCT_EXPERIENCE", "FAQ_BENEFITS_MEDIA_COMBO", "WEAK_MESSAGE_LOW_MEDIA",
        "STRONG_SOCIAL_PROOF_WEAK_CONTACT", "HIGH_TECH_STACK_UX_RISK",
    }
    store = normalize_store(cgawatches_com_bundle())
    discovered = discover_patterns(store)
    for pattern in discovered:
        assert pattern.pattern_id in documented
