"""
V5 spec sections 35-36: a signal we never measured (`null` -- MISSING_DATA)
must not be treated the same as a real, measured falsy value
(OBSERVED_ABSENCE). `review_count=null` alone must never support a
WEAKNESS claim like "Weak Trust Layer".
"""
from __future__ import annotations

from app.schemas.raw import RawBlueprint, RawStoreBundle, RawStoreDoctor, RawStoreRadar
from app.utils.normalization import _signal_present, normalize_store


def test_signal_present_returns_none_for_null_not_false():
    assert _signal_present(None) is None
    assert _signal_present(False) is False
    assert _signal_present(0) is False
    assert _signal_present(True) is True


def _bundle_with_only_null_trust_signal() -> RawStoreBundle:
    return RawStoreBundle(
        store_id="store_null_1",
        domain="nulltrust.example.com",
        radar=RawStoreRadar(domain="nulltrust.example.com", country="US", category="misc", product_count=20),
        doctor=RawStoreDoctor(
            # Every policy_trust signal is null (never measured) -- this
            # must NOT classify as a "Weak Trust Layer" (that would require
            # real, measured absence).
            policy_trust={
                "refund_policy": None,
                "shipping_policy": None,
                "privacy_policy": None,
                "terms": None,
                "about": None,
                "faq": None,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": True},
            product_page={"video": True, "benefits": True},
            technical_ux={"viewport": True},
        ),
        blueprint=RawBlueprint(available=False),
    )


def test_all_null_trust_group_produces_no_trust_candidate():
    from app.insights.evidence_engine import build_candidates

    store = normalize_store(_bundle_with_only_null_trust_signal())
    candidates = build_candidates(store, patterns=[])
    kinds = {c.kind for c in candidates}
    assert "weak_trust_layer" not in kinds
    assert "strong_trust_layer" not in kinds


def _bundle_with_mixed_null_and_real_absence() -> RawStoreBundle:
    return RawStoreBundle(
        store_id="store_null_2",
        domain="mixednull.example.com",
        radar=RawStoreRadar(domain="mixednull.example.com", country="US", category="misc", product_count=20),
        doctor=RawStoreDoctor(
            policy_trust={
                # 2 real, measured absences + 4 unmeasured (null) -- only the
                # 2 real ones may count toward the ratio/evidence.
                "refund_policy": False,
                "shipping_policy": False,
                "privacy_policy": None,
                "terms": None,
                "about": None,
                "faq": None,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": True},
            product_page={"video": True, "benefits": True},
            technical_ux={"viewport": True},
        ),
        blueprint=RawBlueprint(available=False),
    )


def test_null_signals_excluded_from_weakness_evidence():
    from app.insights.evidence_engine import build_candidates

    store = normalize_store(_bundle_with_mixed_null_and_real_absence())
    candidates = build_candidates(store, patterns=[])
    trust = next((c for c in candidates if c.kind == "weak_trust_layer"), None)
    assert trust is not None  # 2/2 known signals absent -> a real weakness
    evidence_fields = {f.field for f in trust.evidence}
    # Only the two REAL absences may appear; the null/unmeasured fields must
    # never be promoted as if they were observed negative evidence.
    assert evidence_fields <= {"refund_policy", "shipping_policy"}
    assert "privacy_policy" not in evidence_fields
    assert "terms" not in evidence_fields
