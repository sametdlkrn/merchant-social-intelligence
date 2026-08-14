"""Safe connectivity check for the read-only Merchant Intelligence API."""
from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.clients.merchant_intelligence import (  # noqa: E402
    MerchantIntelligenceAPIError,
    MerchantIntelligenceClient,
)
from app.config.settings import load_settings  # noqa: E402


def main() -> int:
    """Issue one GET request and print metadata only, never store data."""
    settings = load_settings()
    try:
        with MerchantIntelligenceClient(settings) as client:
            stores = client.list_stores(limit=1)
    except MerchantIntelligenceAPIError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1

    first = stores[0] if stores else {}
    print(
        json.dumps(
            {
                "ok": True,
                "request_method": "GET",
                "stores_returned": len(stores),
                "sample_has_id": bool(first.get("store_id") or first.get("id")),
                "sample_has_domain": bool(first.get("domain")),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
