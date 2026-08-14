"""
Fetches candidate stores from the Merchant Intelligence API and assembles
RawStoreBundle objects (radar + doctor + blueprint).

Concurrency is intentionally low (bounded by settings.concurrency, default 2)
and requests are sequential-by-default unless a small thread pool is used —
this module never launches unbounded parallel requests against the API.
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from app.clients.merchant_intelligence import (
    MerchantIntelligenceAPIError,
    MerchantIntelligenceClient,
)
from app.config.settings import Settings
from app.schemas.raw import RawBlueprint, RawStoreBundle, RawStoreDoctor, RawStoreRadar

logger = logging.getLogger("merchant_social_intelligence.store_selector")


def fetch_store_bundle(client: MerchantIntelligenceClient, store_summary: dict[str, Any]) -> RawStoreBundle:
    store_id = str(store_summary.get("store_id") or store_summary.get("id") or store_summary.get("domain"))
    domain = store_summary.get("domain")
    lookup_key = str(domain or store_id)

    radar_raw = client.get_store_radar(lookup_key)
    doctor_raw = client.get_store_doctor(lookup_key)
    blueprint_raw = client.get_store_blueprint(lookup_key)

    return RawStoreBundle(
        store_id=store_id,
        domain=domain,
        radar=RawStoreRadar(**radar_raw) if radar_raw else None,
        doctor=RawStoreDoctor(**doctor_raw) if doctor_raw else None,
        blueprint=RawBlueprint(**blueprint_raw) if blueprint_raw else RawBlueprint(available=False),
    )


def fetch_candidate_bundles(
    client: MerchantIntelligenceClient,
    settings: Settings,
    limit: int,
) -> tuple[list[RawStoreBundle], list[tuple[str, str]]]:
    """
    Returns (bundles, errors) where errors is a list of (store_id, message)
    for stores that failed to fetch cleanly. Fetch failures for one store
    never abort the whole run.
    """
    summaries = client.list_stores(limit=limit)
    bundles: list[RawStoreBundle] = []
    errors: list[tuple[str, str]] = []

    concurrency = max(1, min(settings.concurrency, 4))  # hard cap regardless of config
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        future_to_summary = {
            pool.submit(fetch_store_bundle, client, summary): summary for summary in summaries
        }
        for future in as_completed(future_to_summary):
            summary = future_to_summary[future]
            store_id = str(summary.get("store_id") or summary.get("id") or "unknown")
            try:
                bundles.append(future.result())
            except MerchantIntelligenceAPIError as exc:
                logger.warning("Skipping store %s: %s", store_id, exc)
                errors.append((store_id, str(exc)))

    return bundles, errors
