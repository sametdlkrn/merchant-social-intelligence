"""
Contrast engine (spec section 8).

Scans the FULL candidate pool (not just the selected graph nodes) for
STRENGTH-vs-WEAKNESS-style contrasts, independent of whether an edge ends
up in the final Graph Story. app/graph/story_tension.py consumes this
module's output rather than re-deriving contrast from StoryEdge objects —
tension is now a semantic-contrast concept, not an edge-scanning one.

A contrast is only ever reported when BOTH sides carry real evidence — we
never invent a contrast to make a story more interesting.
"""
from __future__ import annotations

from app.insights.evidence_engine import StoryCandidate, effective_valence
from app.schemas.insight import Contrast

# (kind_a, kind_b) [order-insensitive] -> contrast type label.
_CONTRAST_TYPES: dict[frozenset, str] = {
    frozenset({"strong_product_page", "weak_trust_layer"}): "GOOD_PRODUCT_PAGE_WEAK_TRUST",
    frozenset({"weak_product_page", "strong_trust_layer"}): "GOOD_PRODUCT_PAGE_WEAK_TRUST",
    frozenset({"photo_reviews", "weak_trust_layer"}): "STRONG_REVIEWS_WEAK_CONTACT",
    frozenset({"product_count", "high_ad_activity"}): "HIGH_CATALOG_LOW_CONVERSION_SIGNAL",
}

def _score(a: StoryCandidate, b: StoryCandidate) -> float:
    base = 55 + 20 * ((a.confidence + b.confidence) / 2) + 15 * ((a.evidence_quality + b.evidence_quality) / 2)
    return round(min(base, 100.0), 2)


def annotate_contrast_strength(candidates: list[StoryCandidate], contrasts: list[Contrast]) -> None:
    """
    Mutates every candidate's `contrast_strength` (0-1) in place, BEFORE
    node selection, so "contrast" can be one of the 7 factors
    app/graph/story_builder.py uses to pick the 4-7 graph nodes.
    """
    by_id = {c.id: c for c in candidates}
    for contrast in contrasts:
        left, right = by_id.get(contrast.left), by_id.get(contrast.right)
        strength = min(contrast.score / 100.0, 1.0)
        if left is not None:
            left.contrast_strength = max(left.contrast_strength, strength)
        if right is not None:
            right.contrast_strength = max(right.contrast_strength, strength)


def detect_contrasts(candidates: list[StoryCandidate]) -> list[Contrast]:
    """
    Dedup is by CANDIDATE ID pair, not kind pair — a Doctor-derived and a
    Blueprint-derived candidate can legitimately share the same `kind`
    (e.g. both are "weak_trust_layer") while being distinct, separately
    evidenced candidates (see app/insights/evidence_engine.py's
    _blueprint_candidates / _doctor_trust_candidate — the two sources are
    deliberately kept separate, never merged). If we deduped by kind, only
    whichever one happened to be evaluated first would ever get a contrast
    (and therefore contrast_strength / key-insight priority) — the other
    would silently lose out for no principled reason. Deduping by id lets
    both corroborating candidates register their own contrast against the
    same counterpart.
    """
    contrasts: list[Contrast] = []
    seen: set[frozenset] = set()

    for i, a in enumerate(candidates):
        for b in candidates[i + 1 :]:
            if not a.evidence or not b.evidence:
                continue
            va, vb = effective_valence(a), effective_valence(b)
            id_pair_key = frozenset({a.id, b.id})
            kind_pair_key = frozenset({a.kind, b.kind})
            if id_pair_key in seen:
                continue

            # Explicit known pair.
            if kind_pair_key in _CONTRAST_TYPES:
                seen.add(id_pair_key)
                contrasts.append(
                    Contrast(
                        type=_CONTRAST_TYPES[kind_pair_key],
                        left=a.id,
                        right=b.id,
                        score=_score(a, b),
                        evidence=[f"{fact.field}={fact.value}" for fact in (a.evidence[:2] + b.evidence[:2])],
                    )
                )
                continue

            # A STRENGTH paired with a genuinely opposite-valence
            # DIAGNOSIS/WEAKNESS/RECOMMENDATION topic (e.g. strong product
            # page vs a messaging-clarity recommendation's underlying
            # weakness) — only when both sides have real, distinct
            # evidence and opposite valence.
            if va != 0 and vb != 0 and va != vb:
                seen.add(id_pair_key)
                positive, negative = (a, b) if va > 0 else (b, a)
                # A strong product/execution signal contrasted with a
                # genuinely-evidenced messaging/clarity weakness (not a
                # bare recommendation, which carries no valence) reads as
                # "execution vs messaging" rather than a generic contrast.
                contrast_type = "STRONG_VS_WEAK"
                if positive.kind == "strong_product_page" and any(
                    kw in negative.label.lower() for kw in ("message", "messaging", "promise", "clarity")
                ):
                    contrast_type = "EXECUTION_VS_MESSAGING"

                contrasts.append(
                    Contrast(
                        type=contrast_type,
                        left=positive.id,
                        right=negative.id,
                        score=_score(a, b),
                        evidence=[f"{fact.field}={fact.value}" for fact in (a.evidence[:2] + b.evidence[:2])],
                    )
                )

    return contrasts
