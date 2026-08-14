from pathlib import Path

from app.scoring.pattern_engine import evaluate_patterns, load_pattern_definitions
from app.utils.normalization import normalize_store
from tests.fixtures.sample_bundles import complete_high_integrity_bundle, high_trust_low_social_bundle

PATTERNS_PATH = Path(__file__).resolve().parents[1] / "app" / "config" / "patterns.yaml"


def test_low_product_high_ads_pattern_matches():
    store = normalize_store(complete_high_integrity_bundle())
    pattern_defs = load_pattern_definitions(PATTERNS_PATH)
    matches = evaluate_patterns(store, pattern_defs)
    match_ids = {m.id for m in matches}
    assert "LOW_PRODUCT_HIGH_ADS" in match_ids
    assert "SMALL_CATALOG_STRONG_AD_ACTIVITY" in match_ids


def test_high_trust_low_social_pattern_matches():
    store = normalize_store(high_trust_low_social_bundle())
    pattern_defs = load_pattern_definitions(PATTERNS_PATH)
    matches = evaluate_patterns(store, pattern_defs)
    match_ids = {m.id for m in matches}
    assert "HIGH_TRUST_LOW_SOCIAL_PRESENCE" in match_ids


def test_pattern_match_carries_evidence():
    store = normalize_store(complete_high_integrity_bundle())
    pattern_defs = load_pattern_definitions(PATTERNS_PATH)
    matches = evaluate_patterns(store, pattern_defs)
    assert all(m.evidence for m in matches)
