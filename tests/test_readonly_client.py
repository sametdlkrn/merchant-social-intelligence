from dataclasses import replace
from pathlib import Path

import httpx
import pytest

from app.clients.merchant_intelligence import MerchantIntelligenceAPIError, MerchantIntelligenceClient
from app.config.settings import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(
        api_base_url="https://merchant.test",
        api_key="read-only-test-key",
        timeout_seconds=1,
        max_retries=0,
        concurrency=1,
        exports_dir=Path("exports"),
        social_score_config=Path("social_score.yaml"),
        patterns_config=Path("patterns.yaml"),
        publishability_config=Path("publishability.yaml"),
    )


def test_api_key_is_optional_for_local_readonly_service(settings: Settings) -> None:
    client = MerchantIntelligenceClient(replace(settings, api_key=""))
    client.close()


def test_list_stores_uses_get_and_bearer_auth(settings: Settings) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"items": [{"id": "1", "domain": "example.com"}]})

    transport = httpx.MockTransport(handler)
    http_client = httpx.Client(base_url=settings.api_base_url, transport=transport)
    with MerchantIntelligenceClient(settings, http_client=http_client) as client:
        stores = client.list_stores(limit=1)

    assert stores[0]["id"] == "1"
    assert seen[0].method == "GET"
    assert seen[0].headers["authorization"] == "Bearer read-only-test-key"
    assert seen[0].url.params["limit"] == "1"
    assert seen[0].url.path == "/api/stores"


def test_list_stores_omits_auth_header_without_api_key(settings: Settings) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"items": []})

    http_client = httpx.Client(
        base_url=settings.api_base_url,
        transport=httpx.MockTransport(handler),
    )
    with MerchantIntelligenceClient(replace(settings, api_key=""), http_client=http_client) as client:
        client.list_stores(limit=1)

    assert "authorization" not in seen[0].headers
