"""
Normalization: RawStoreBundle -> NormalizedStore.

Keeps raw and normalized data strictly separate. This module only reads
from Raw* models and only writes Normalized* models — it never mutates the
raw objects.
"""
from __future__ import annotations

from typing import Any

from app.schemas.raw import RawStoreBundle
from app.schemas.store import (
    NormalizedBlueprint,
    NormalizedDoctor,
    NormalizedDoctorSignal,
    NormalizedRadar,
    NormalizedStore,
)

# StoreDoctor signal -> group, as described in the spec.
DOCTOR_SIGNAL_GROUPS: dict[str, str] = {
    "refund_policy": "policy_trust",
    "shipping_policy": "policy_trust",
    "privacy_policy": "policy_trust",
    "terms": "policy_trust",
    "about": "policy_trust",
    "faq": "policy_trust",
    "contact_page": "contact_conversion",
    "email": "contact_conversion",
    "live_chat": "contact_conversion",
    "viewport": "technical_ux",
    "sticky_cta": "technical_ux",
    "scripts_count": "technical_ux",
    "video": "product_page",
    "urgency": "product_page",
    "benefits": "product_page",
    "review_app": "product_page",
    "photo_reviews": "product_page",
    "rating": "product_page",
}

# Fields StoreRadar must have populated for a store to be considered for
# the pilot dataset (see data_completeness scoring below).
RADAR_CRITICAL_FIELDS = ["domain", "country", "category", "product_count", "theme"]
DOCTOR_CRITICAL_SIGNAL_GROUPS = ["policy_trust", "contact_conversion", "product_page"]


def _normalize_radar(raw_radar: Any) -> NormalizedRadar:
    if raw_radar is None:
        return NormalizedRadar()

    social_accounts = raw_radar.social_accounts or {}
    meta_ads = raw_radar.meta_ads or {}

    return NormalizedRadar(
        domain=raw_radar.domain,
        country=raw_radar.country,
        category=raw_radar.category,
        product_count=raw_radar.product_count,
        theme=raw_radar.theme,
        apps=list(raw_radar.apps or []),
        currency=raw_radar.currency,
        has_email=bool(raw_radar.email),
        social_platforms=[k for k, v in social_accounts.items() if v],
        ads_active=bool(meta_ads.get("active")) if meta_ads else False,
        ads_count=meta_ads.get("count") if meta_ads else None,
        shopify_verified=raw_radar.shopify_verified,
        product_verified=(raw_radar.product_verification or {}).get("verified")
        if raw_radar.product_verification
        else None,
    )


def _signal_present(value: Any) -> Any:
    """
    Whether a raw StoreDoctor signal value counts as "present"/positive --
    or None when we simply never measured it (V5 spec sections 35-36:
    MISSING_DATA vs OBSERVED_ABSENCE). `review_count=null` means "we don't
    know", not "there are zero reviews" -- so it must never register as
    negative evidence the way a real, measured `review_count=0` would.

    Booleans are used as-is. Numeric values (e.g. gallery_image_count=0,
    benefit_count=8) are present only when > 0 — a zero count is a real,
    meaningful, MEASURED absence ("observed zero"), not "present". A raw
    `None`/missing value stays `None` (unknown/unavailable) rather than
    being folded into "absent" -- see NormalizedDoctorSignal.present's
    Optional[bool] type. Anything else falls back to not-None/not-empty.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value > 0
    return value != ""


def _flatten_doctor_group(group_name: str, group_data: dict[str, Any]) -> list[NormalizedDoctorSignal]:
    signals: list[NormalizedDoctorSignal] = []
    for key, value in (group_data or {}).items():
        resolved_group = DOCTOR_SIGNAL_GROUPS.get(key, group_name)
        signals.append(
            NormalizedDoctorSignal(name=key, group=resolved_group, present=_signal_present(value), value=value)
        )
    return signals


def _normalize_doctor(raw_doctor: Any) -> NormalizedDoctor:
    if raw_doctor is None:
        return NormalizedDoctor()

    signals: list[NormalizedDoctorSignal] = []
    signals += _flatten_doctor_group("policy_trust", raw_doctor.policy_trust or {})
    signals += _flatten_doctor_group("contact_conversion", raw_doctor.contact_conversion or {})
    signals += _flatten_doctor_group("product_page", raw_doctor.product_page or {})
    signals += _flatten_doctor_group("technical_ux", raw_doctor.technical_ux or {})
    return NormalizedDoctor(signals=signals)


def _normalize_blueprint(raw_blueprint: Any) -> NormalizedBlueprint:
    if raw_blueprint is None or not raw_blueprint.available:
        return NormalizedBlueprint(blueprint_available=False)
    return NormalizedBlueprint(
        blueprint_available=True,
        insight=raw_blueprint.insight,
        recommendations=raw_blueprint.recommendations or [],
    )


def compute_data_completeness_score(store: NormalizedStore) -> float:
    """
    Returns a 0-100 completeness score.

    Weighting (heuristic, configurable in future versions):
      * 50%: fraction of RADAR_CRITICAL_FIELDS populated
      * 35%: fraction of DOCTOR_CRITICAL_SIGNAL_GROUPS with >=1 signal present
      * 15%: Blueprint available
    """
    radar_dict = store.radar.model_dump()
    radar_filled = sum(1 for f in RADAR_CRITICAL_FIELDS if radar_dict.get(f) not in (None, "", []))
    radar_score = radar_filled / len(RADAR_CRITICAL_FIELDS)

    doctor_group_hits = 0
    for group in DOCTOR_CRITICAL_SIGNAL_GROUPS:
        if any(s.group == group for s in store.doctor.signals):
            doctor_group_hits += 1
    doctor_score = doctor_group_hits / len(DOCTOR_CRITICAL_SIGNAL_GROUPS)

    blueprint_score = 1.0 if store.blueprint.blueprint_available else 0.0

    total = (radar_score * 0.50) + (doctor_score * 0.35) + (blueprint_score * 0.15)
    return round(total * 100, 2)


def normalize_store(bundle: RawStoreBundle) -> NormalizedStore:
    radar = _normalize_radar(bundle.radar)
    doctor = _normalize_doctor(bundle.doctor)
    blueprint = _normalize_blueprint(bundle.blueprint)

    store = NormalizedStore(
        store_id=bundle.store_id,
        domain=bundle.domain or radar.domain or bundle.store_id,
        radar=radar,
        doctor=doctor,
        blueprint=blueprint,
    )
    store.data_completeness_score = compute_data_completeness_score(store)
    return store
