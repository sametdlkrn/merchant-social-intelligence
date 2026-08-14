from app.utils.normalization import normalize_store
from tests.fixtures.sample_bundles import complete_high_integrity_bundle, incomplete_bundle


def test_normalize_store_maps_radar_fields():
    store = normalize_store(complete_high_integrity_bundle())
    assert store.domain == "tiny-catalog-ads.example.com"
    assert store.radar.product_count == 3
    assert store.radar.ads_active is True
    assert store.radar.ads_count == 240
    assert "Klaviyo" in store.radar.apps
    assert store.radar.has_email is True
    assert "instagram" in store.radar.social_platforms


def test_normalize_store_flattens_doctor_signals_into_groups():
    store = normalize_store(complete_high_integrity_bundle())
    refund = store.doctor.get("refund_policy")
    assert refund is not None
    assert refund.group == "policy_trust"
    assert refund.present is False

    product_page_signals = store.doctor.group("product_page")
    assert len(product_page_signals) == 6


def test_normalize_store_handles_missing_data_gracefully():
    store = normalize_store(incomplete_bundle())
    assert store.radar.product_count is None
    assert store.doctor.signals == []
    assert store.blueprint.blueprint_available is False
