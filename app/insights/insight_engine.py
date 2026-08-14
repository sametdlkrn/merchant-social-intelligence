"""
Insight generation.

Produces OBSERVED / DIAGNOSED / INFERRED insights, each with evidence.
Nothing here invents facts: OBSERVED insights restate raw signals,
DIAGNOSED insights combine 2+ observed signals into a health judgement,
and INFERRED insights are explicitly softer, lower-confidence hypotheses
derived from DIAGNOSED insights + patterns. Every insight must cite
evidence — insights with no evidence are dropped.
"""
from __future__ import annotations

from app.schemas.insight import Insight, InsightType, PatternMatch
from app.schemas.store import NormalizedStore


def _observed_insights(store: NormalizedStore) -> list[Insight]:
    insights: list[Insight] = []

    if store.radar.product_count is not None:
        insights.append(
            Insight(
                type=InsightType.OBSERVED,
                title=f"Product count: {store.radar.product_count}",
                confidence=1.0,
                evidence=[f"radar.product_count={store.radar.product_count}"],
            )
        )

    refund = store.doctor.get("refund_policy")
    if refund is not None and refund.present is False:
        insights.append(
            Insight(
                type=InsightType.OBSERVED,
                title="Missing refund policy",
                confidence=1.0,
                evidence=["doctor.signal.refund_policy=false"],
            )
        )

    if store.radar.ads_active:
        insights.append(
            Insight(
                type=InsightType.OBSERVED,
                title=f"Active ad campaigns (count={store.radar.ads_count})",
                confidence=1.0,
                evidence=[f"radar.ads_active=true", f"radar.ads_count={store.radar.ads_count}"],
            )
        )

    return insights


def _diagnosed_insights(store: NormalizedStore) -> list[Insight]:
    insights: list[Insight] = []

    trust_signals = store.doctor.group("policy_trust")
    trust_present = [s for s in trust_signals if s.present]
    if trust_signals and len(trust_present) <= max(1, len(trust_signals) // 3):
        missing = [s.name for s in trust_signals if not s.present]
        insights.append(
            Insight(
                type=InsightType.DIAGNOSED,
                title="Weak trust layer",
                confidence=0.85,
                evidence=[f"doctor.signal.{name}=false" for name in missing],
            )
        )

    contact_signals = store.doctor.group("contact_conversion")
    contact_present = [s for s in contact_signals if s.present]
    if contact_signals and not contact_present:
        insights.append(
            Insight(
                type=InsightType.DIAGNOSED,
                title="No conversion/contact layer detected",
                confidence=0.8,
                evidence=[f"doctor.signal.{s.name}=false" for s in contact_signals],
            )
        )

    return insights


def _inferred_insights(store: NormalizedStore, patterns: list[PatternMatch]) -> list[Insight]:
    insights: list[Insight] = []

    weak_trust = any(s.group == "policy_trust" and s.present for s in store.doctor.signals) is False
    if weak_trust and store.doctor.group("policy_trust"):
        insights.append(
            Insight(
                type=InsightType.INFERRED,
                title="Possible conversion friction from trust gaps",
                confidence=0.55,
                evidence=[f"doctor.signal.{s.name}=false" for s in store.doctor.group("policy_trust")],
            )
        )

    for pattern in patterns:
        insights.append(
            Insight(
                type=InsightType.INFERRED,
                title=f"Pattern-driven hypothesis: {pattern.title}",
                confidence=round(pattern.confidence * 0.8, 2),
                evidence=list(pattern.evidence),
            )
        )

    return insights


def generate_insights(store: NormalizedStore, patterns: list[PatternMatch]) -> list[Insight]:
    insights = (
        _observed_insights(store)
        + _diagnosed_insights(store)
        + _inferred_insights(store, patterns)
    )
    # Evidence is mandatory — drop anything that somehow ended up without it.
    return [i for i in insights if i.evidence]
