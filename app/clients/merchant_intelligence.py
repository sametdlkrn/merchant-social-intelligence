"""
Merchant Intelligence API client — READ ONLY.

Hard rules enforced by this module:
  * Only HTTP GET is exposed. There is no method here that can issue a
    POST/PUT/PATCH/DELETE against the Merchant Intelligence API.
  * The API key is read from settings (env), never hard-coded, and never
    included in log output (see _redact_headers).
  * Retries are conservative (small fixed count, exponential backoff with
    jitter) and concurrency is capped low by default, so this client never
    hammers the upstream API.

This client knows nothing about normalization — it returns raw JSON /
RawStoreBundle-shaped dicts. Normalization happens in app/utils/normalization.py.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)

from app.config.settings import Settings

logger = logging.getLogger("merchant_social_intelligence.mi_client")

RETRIABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class MerchantIntelligenceAPIError(RuntimeError):
    """Raised for any non-retriable or exhausted-retry API failure."""


def _redact_headers(headers: dict[str, str]) -> dict[str, str]:
    redacted = dict(headers)
    if "Authorization" in redacted:
        redacted["Authorization"] = "***REDACTED***"
    return redacted


class _RetriableStatus(Exception):
    def __init__(self, status_code: int):
        self.status_code = status_code
        super().__init__(f"retriable status {status_code}")


class MerchantIntelligenceClient:
    """
    Thin, read-only HTTP client for the Merchant Intelligence API.

    Usage:
        client = MerchantIntelligenceClient(settings)
        stores = client.list_stores(limit=20)
        radar = client.get_store_radar(domain)
        doctor = client.get_store_doctor(domain)
        blueprint = client.get_store_blueprint(domain)
    """

    def __init__(self, settings: Settings, http_client: Optional[httpx.Client] = None):
        if not settings.api_base_url:
            raise MerchantIntelligenceAPIError(
                "MI_API_BASE_URL is not set. Configure it in .env (see .env.example)."
            )
        self._settings = settings
        self._base_url = settings.api_base_url.rstrip("/")
        self._client = http_client or httpx.Client(
            base_url=self._base_url,
            timeout=settings.timeout_seconds,
        )
        self._max_retries = max(0, settings.max_retries)

    # -- lifecycle -----------------------------------------------------
    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "MerchantIntelligenceClient":
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()

    # -- public read-only endpoints -------------------------------------
    def list_stores(self, limit: int = 20, offset: int = 0) -> list[dict[str, Any]]:
        """Return a page of candidate store summaries."""
        data = self._get(
            "/api/stores",
            params={
                "limit": limit,
                "offset": offset,
                "has_email": True,
                "has_apps": True,
                "has_theme": True,
            },
        )
        if isinstance(data, dict):
            return data.get("items") or data.get("stores") or []
        return list(data)

    def get_store_detail(self, domain: str) -> dict[str, Any]:
        return self._get(f"/api/stores/{domain}")

    def get_store_radar(self, domain: str) -> dict[str, Any]:
        detail = self.get_store_detail(domain)
        raw = detail.get("store_radar", detail)
        return self._adapt_radar(raw or {}, detail.get("meta_ads"))

    def get_store_doctor(self, domain: str) -> dict[str, Any]:
        try:
            raw = self._get(f"/api/store-doctor/{domain}")
        except MerchantIntelligenceAPIError as exc:
            if "404" not in str(exc):
                raise
            detail = self.get_store_detail(domain)
            raw = detail.get("store_doctor") or {}
        return self._adapt_doctor(raw or {})

    def get_store_blueprint(self, domain: str) -> dict[str, Any]:
        """
        Returns {"blueprint_available": False} when Blueprint has no
        analysis for this store. We never fabricate Blueprint content.
        """
        try:
            raw = self._get(f"/api/blueprint/{domain}")
        except MerchantIntelligenceAPIError as exc:
            if "404" in str(exc):
                return {"blueprint_available": False}
            raise
        return self._adapt_blueprint(raw or {})

    # -- internal --------------------------------------------------------
    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self._settings.api_key:
            headers["Authorization"] = f"Bearer {self._settings.api_key}"
        return headers

    def _adapt_radar(self, raw: dict[str, Any], meta_ads: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        social_links = raw.get("social_links") or raw.get("social_accounts") or {}
        return {
            **raw,
            "product_count": raw.get("product_count") or raw.get("final_product_count"),
            "social_accounts": social_links,
            "meta_ads": raw.get("meta_ads") or meta_ads,
            "shopify_verified": raw.get("shopify_verified")
            if "shopify_verified" in raw
            else raw.get("is_shopify"),
        }

    def _adapt_doctor(self, raw: dict[str, Any]) -> dict[str, Any]:
        trust = raw.get("trust") or {}
        conversion = raw.get("conversion") or {}
        product_page = raw.get("product_page") or {}
        raw_signals = raw.get("raw") or {}
        return {
            **raw,
            "policy_trust": raw.get("policy_trust") or trust,
            "contact_conversion": raw.get("contact_conversion")
            or {
                "has_contact": trust.get("has_contact"),
                "contact_email_visible": trust.get("contact_email_visible"),
                "has_live_chat": trust.get("has_live_chat"),
            },
            "product_page": product_page,
            "technical_ux": raw.get("technical_ux")
            or {
                "has_mobile_viewport": raw_signals.get("has_mobile_viewport"),
                "has_sticky_cta": conversion.get("has_sticky_cta"),
                "third_party_script_count": raw_signals.get("third_party_script_count"),
            },
        }

    def _adapt_blueprint(self, raw: dict[str, Any]) -> dict[str, Any]:
        sections = raw.get("sections") or {}
        return {
            **raw,
            "available": raw.get("available", raw.get("blueprint_available", False)),
            "recommendations": raw.get("recommendations") or sections.get("actions") or [],
        }

    def _get(self, path: str, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        @retry(
            reraise=True,
            stop=stop_after_attempt(self._max_retries + 1),
            wait=wait_random_exponential(multiplier=0.5, max=8),
            retry=retry_if_exception_type(_RetriableStatus),
        )
        def _do_request() -> httpx.Response:
            logger.debug(
                "GET %s params=%s headers=%s",
                path,
                params,
                _redact_headers(self._headers()),
            )
            response = self._client.get(path, params=params, headers=self._headers())
            if response.status_code in RETRIABLE_STATUS_CODES:
                raise _RetriableStatus(response.status_code)
            return response

        try:
            response = _do_request()
        except _RetriableStatus as exc:
            raise MerchantIntelligenceAPIError(
                f"GET {path} failed after retries with status {exc.status_code}"
            ) from exc
        except httpx.HTTPError as exc:
            raise MerchantIntelligenceAPIError(f"GET {path} transport error: {exc}") from exc

        if response.status_code == 404:
            raise MerchantIntelligenceAPIError(f"GET {path} -> 404 Not Found")
        if response.status_code >= 400:
            raise MerchantIntelligenceAPIError(
                f"GET {path} -> {response.status_code}: {response.text[:300]}"
            )

        try:
            return response.json()
        except ValueError as exc:
            raise MerchantIntelligenceAPIError(f"GET {path} returned non-JSON body") from exc
