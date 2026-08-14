"""
Pattern Discovery V2 (V4 spec section 13-14).

Distinct from app/scoring/pattern_engine.py's single-boolean-rule patterns
(kept as-is, still feeds the physical STORE graph and social_score's
`pattern_strength`). This module looks for MULTI-EVIDENCE combinations
across semantic_evidence_clusters -- a pattern here is never a single
field check, it's a real combination (e.g. "3+ PRODUCT_MEDIA signals
present" rather than "gallery_image_count > 0").

Deterministic, rule-based (no ML). Every match carries `confidence`,
`supporting_evidence` (the actual field=value facts), and
`semantic_clusters` (which clusters were involved) -- never a bare
boolean.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.insights.semantic_clusters import (
    CATALOG,
    CONVERSION,
    MESSAGE_CLARITY,
    PRODUCT_MEDIA,
    SOCIAL_PROOF,
    TECH_STACK,
    TRUST,
    classify_field_cluster,
)
from app.schemas.insight import DiscoveredPattern
from app.schemas.store import NormalizedStore


def _cluster_signals(store: NormalizedStore) -> dict[str, list]:
    by_cluster: dict[str, list] = {}
    for signal in store.doctor.signals:
        cluster = classify_field_cluster(signal.name)
        by_cluster.setdefault(cluster, []).append(signal)
    return by_cluster


def _present_count(signals: list) -> int:
    return sum(1 for s in signals if s.present)


def _absent_ratio(signals: list) -> float:
    if not signals:
        return 0.0
    return 1 - (_present_count(signals) / len(signals))


def _facts(signals: list, present: bool) -> list[str]:
    return [f"{s.name}={s.value!r}" for s in signals if s.present == present]


@dataclass
class _Rule:
    pattern_id: str
    check: callable  # (by_cluster, store) -> (matched: bool, confidence: float, supporting: list[str], clusters: list[str])


def _media_rich_product_page(by_cluster, store) -> tuple[bool, float, list[str], list[str]]:
    media = by_cluster.get(PRODUCT_MEDIA, [])
    present = _present_count(media)
    if present >= 3:
        confidence = min(0.6 + 0.1 * present, 0.95)
        return True, confidence, _facts(media, True), [PRODUCT_MEDIA]
    return False, 0.0, [], []


def _content_rich_but_message_weak(by_cluster, store) -> tuple[bool, float, list[str], list[str]]:
    media = by_cluster.get(PRODUCT_MEDIA, [])
    message = by_cluster.get(MESSAGE_CLARITY, [])
    if _present_count(media) >= 3 and message and _absent_ratio(message) >= 0.5:
        supporting = _facts(media, True) + _facts(message, False)
        return True, 0.75, supporting, [PRODUCT_MEDIA, MESSAGE_CLARITY]
    return False, 0.0, [], []


def _strong_product_page_low_trust(by_cluster, store) -> tuple[bool, float, list[str], list[str]]:
    media = by_cluster.get(PRODUCT_MEDIA, [])
    trust = by_cluster.get(TRUST, [])
    if _present_count(media) >= 2 and trust and _absent_ratio(trust) >= 0.6:
        supporting = _facts(media, True) + _facts(trust, False)
        return True, 0.7, supporting, [PRODUCT_MEDIA, TRUST]
    return False, 0.0, [], []


def _high_catalog_low_product_experience(by_cluster, store) -> tuple[bool, float, list[str], list[str]]:
    count = store.radar.product_count
    media = by_cluster.get(PRODUCT_MEDIA, [])
    if count is not None and count >= 150 and media and _absent_ratio(media) >= 0.6:
        supporting = [f"product_count={count}"] + _facts(media, False)
        return True, 0.65, supporting, [CATALOG, PRODUCT_MEDIA]
    return False, 0.0, [], []


def _faq_benefits_media_combo(by_cluster, store) -> tuple[bool, float, list[str], list[str]]:
    media = by_cluster.get(PRODUCT_MEDIA, [])
    faq_present = any(s.present and "faq" in s.name.lower() for s in media)
    benefit_present = any(s.present and "benefit" in s.name.lower() for s in media)
    image_present = any(s.present and ("gallery" in s.name.lower() or "gif" in s.name.lower() or "video" in s.name.lower()) for s in media)
    if faq_present and benefit_present and image_present:
        supporting = _facts(media, True)
        return True, 0.85, supporting, [PRODUCT_MEDIA]
    return False, 0.0, [], []


def _weak_message_low_media(by_cluster, store) -> tuple[bool, float, list[str], list[str]]:
    media = by_cluster.get(PRODUCT_MEDIA, [])
    message = by_cluster.get(MESSAGE_CLARITY, [])
    if media and message and _absent_ratio(media) >= 0.6 and _absent_ratio(message) >= 0.5:
        supporting = _facts(media, False) + _facts(message, False)
        return True, 0.7, supporting, [PRODUCT_MEDIA, MESSAGE_CLARITY]
    return False, 0.0, [], []


def _strong_social_proof_weak_contact(by_cluster, store) -> tuple[bool, float, list[str], list[str]]:
    social = by_cluster.get(SOCIAL_PROOF, [])
    conversion = by_cluster.get(CONVERSION, [])
    if social and _present_count(social) >= 1 and conversion and _absent_ratio(conversion) >= 0.6:
        supporting = _facts(social, True) + _facts(conversion, False)
        return True, 0.65, supporting, [SOCIAL_PROOF, CONVERSION]
    return False, 0.0, [], []


def _high_tech_stack_ux_risk(by_cluster, store) -> tuple[bool, float, list[str], list[str]]:
    tech = by_cluster.get(TECH_STACK, [])
    scripts_signal = next((s for s in tech if "scripts_count" in s.name), None)
    viewport_signal = next((s for s in tech if s.name == "viewport"), None)
    if scripts_signal and isinstance(scripts_signal.value, (int, float)) and scripts_signal.value >= 20 and viewport_signal and not viewport_signal.present:
        supporting = [f"scripts_count={scripts_signal.value!r}", "viewport=False"]
        return True, 0.6, supporting, [TECH_STACK]
    return False, 0.0, [], []


_RULES: list[_Rule] = [
    _Rule("MEDIA_RICH_PRODUCT_PAGE", _media_rich_product_page),
    _Rule("CONTENT_RICH_BUT_MESSAGE_WEAK", _content_rich_but_message_weak),
    _Rule("STRONG_PRODUCT_PAGE_LOW_TRUST", _strong_product_page_low_trust),
    _Rule("HIGH_CATALOG_LOW_PRODUCT_EXPERIENCE", _high_catalog_low_product_experience),
    _Rule("FAQ_BENEFITS_MEDIA_COMBO", _faq_benefits_media_combo),
    _Rule("WEAK_MESSAGE_LOW_MEDIA", _weak_message_low_media),
    _Rule("STRONG_SOCIAL_PROOF_WEAK_CONTACT", _strong_social_proof_weak_contact),
    _Rule("HIGH_TECH_STACK_UX_RISK", _high_tech_stack_ux_risk),
]


def discover_patterns(store: NormalizedStore) -> list[DiscoveredPattern]:
    by_cluster = _cluster_signals(store)
    discovered: list[DiscoveredPattern] = []
    for rule in _RULES:
        matched, confidence, supporting, clusters = rule.check(by_cluster, store)
        if matched and supporting:  # NO EVIDENCE -> NO CLAIM applies here too
            discovered.append(
                DiscoveredPattern(
                    pattern_id=rule.pattern_id,
                    confidence=round(confidence, 2),
                    supporting_evidence=supporting,
                    semantic_clusters=clusters,
                )
            )
    return discovered
