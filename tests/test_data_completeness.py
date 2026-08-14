from app.utils.normalization import normalize_store
from app.utils.pilot_selection import is_pilot_eligible, select_pilot_stores
from tests.fixtures.sample_bundles import complete_high_integrity_bundle, incomplete_bundle


def test_complete_store_has_high_completeness_score():
    store = normalize_store(complete_high_integrity_bundle())
    assert store.data_completeness_score >= 70.0


def test_incomplete_store_has_low_completeness_score():
    store = normalize_store(incomplete_bundle())
    assert store.data_completeness_score < 70.0


def test_pilot_eligibility_filters_incomplete_stores():
    complete = normalize_store(complete_high_integrity_bundle())
    incomplete = normalize_store(incomplete_bundle())
    assert is_pilot_eligible(complete) is True
    assert is_pilot_eligible(incomplete) is False


def test_select_pilot_stores_respects_limit_and_cap():
    complete = normalize_store(complete_high_integrity_bundle())
    stores = [complete] * 10
    selected = select_pilot_stores(stores, limit=3)
    assert len(selected) == 3

    over_cap = select_pilot_stores(stores, limit=1000)
    assert len(over_cap) <= 50
