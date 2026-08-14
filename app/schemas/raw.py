"""
Raw API response models.

These mirror (loosely) whatever the Merchant Intelligence API returns for
StoreRadar, StoreDoctor and Blueprint. They are intentionally permissive
(`extra="allow"`) because we do not control the upstream schema and we do
not want normalization to fail just because the API adds a new field.

IMPORTANT: raw models are never sent to social output. They are kept
strictly separate from normalized/publishable data (see app/schemas/store.py
and app/content/publish_sanitizer.py).
"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class RawModel(BaseModel):
    model_config = ConfigDict(extra="allow")


class RawStoreRadar(RawModel):
    """Observable characteristics of the store, as returned by the API."""

    domain: Optional[str] = None
    country: Optional[str] = None
    category: Optional[str] = None
    product_count: Optional[int] = None
    theme: Optional[str] = None
    apps: Optional[list[str]] = None
    currency: Optional[str] = None
    email: Optional[str] = None
    social_accounts: Optional[dict[str, Any]] = None
    meta_ads: Optional[dict[str, Any]] = None
    shopify_verified: Optional[bool] = None
    product_verification: Optional[dict[str, Any]] = None
    metadata: Optional[dict[str, Any]] = None


class RawStoreDoctor(RawModel):
    """Store health / diagnostic signals, as returned by the API."""

    policy_trust: Optional[dict[str, Any]] = None
    contact_conversion: Optional[dict[str, Any]] = None
    product_page: Optional[dict[str, Any]] = None
    technical_ux: Optional[dict[str, Any]] = None


class RawBlueprint(RawModel):
    """
    Existing Blueprint analysis, if available.

    We never synthesize Blueprint results from Radar/Doctor data. If the
    API has nothing for a store, `available=False` and nothing else should
    be populated.
    """

    available: bool = False
    insight: Optional[str] = None
    recommendations: Optional[list[dict[str, Any]]] = None
    raw: Optional[dict[str, Any]] = None


class RawStoreBundle(RawModel):
    """Everything the API returned for one store, prior to normalization."""

    store_id: str
    domain: Optional[str] = None
    radar: Optional[RawStoreRadar] = None
    doctor: Optional[RawStoreDoctor] = None
    blueprint: Optional[RawBlueprint] = None
