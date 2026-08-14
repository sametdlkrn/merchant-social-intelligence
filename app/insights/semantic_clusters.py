"""
Semantic evidence clusters (V4 spec section 3).

Groups raw evidence fields by what they're actually ABOUT, independent of
which StoreDoctor group they happen to live in. Used for:
  * redundant-evidence suppression (max 1-2 evidence per cluster promoted
    into a story) — see app/insights/evidence_ranker.py
  * multi-evidence pattern discovery (e.g. MEDIA_RICH_PRODUCT_PAGE fires
    when the PRODUCT_MEDIA cluster has enough present signals) — see
    app/scoring/pattern_discovery.py
  * cluster-based contrast detection — see app/graph/contrast_engine.py
  * story fingerprint V2 — see app/content/content_generator.py
"""
from __future__ import annotations

EvidenceCluster = str

MESSAGE_CLARITY = "MESSAGE_CLARITY"
PRODUCT_MEDIA = "PRODUCT_MEDIA"
TRUST = "TRUST"
SOCIAL_PROOF = "SOCIAL_PROOF"
CONVERSION = "CONVERSION"
CATALOG = "CATALOG"
TECH_STACK = "TECH_STACK"
OTHER = "OTHER"

ALL_CLUSTERS = (
    MESSAGE_CLARITY,
    PRODUCT_MEDIA,
    TRUST,
    SOCIAL_PROOF,
    CONVERSION,
    CATALOG,
    TECH_STACK,
    OTHER,
)

# Ordered (specific -> generic) keyword rules on the raw field name. First
# match wins. Kept as simple substring rules (deterministic, no ML) —
# extend this table rather than hard-coding cluster logic elsewhere.
_FIELD_KEYWORDS: tuple[tuple[EvidenceCluster, tuple[str, ...]], ...] = (
    (MESSAGE_CLARITY, ("headline_clarity", "headline", "title", "promise", "clarity", "tagline", "message")),
    (PRODUCT_MEDIA, ("gallery", "image", "video", "gif", "media", "photo")),
    (SOCIAL_PROOF, ("review", "rating", "testimonial", "photo_reviews", "ugc")),
    (TRUST, ("refund", "privacy", "shipping_policy", "terms", "about", "faq", "trust", "policy")),
    (CONVERSION, ("cta", "checkout", "contact", "live_chat", "urgency", "conversion", "cart")),
    (CATALOG, ("product_count", "category", "apps_count", "catalog")),
    (TECH_STACK, ("viewport", "sticky_cta", "scripts_count", "technical", "theme", "app")),
)

# A handful of fields carry real diagnostic weight even though their name
# alone would fall into a generic bucket -- these are pinned explicitly so
# _FIELD_KEYWORDS ordering doesn't misfile them.
_FIELD_OVERRIDES: dict[str, EvidenceCluster] = {
    "benefit_count": PRODUCT_MEDIA,
    "benefits": PRODUCT_MEDIA,
    "has_product_page_faq": PRODUCT_MEDIA,
    "review_app": SOCIAL_PROOF,
    "email": CONVERSION,
    "contact_page": CONVERSION,
    # "photo_reviews" would otherwise match PRODUCT_MEDIA's "photo" keyword
    # before ever reaching SOCIAL_PROOF's "review" keyword -- it's a
    # review/social-proof signal, not raw product media.
    "photo_reviews": SOCIAL_PROOF,
}


def classify_field_cluster(field_name: str) -> EvidenceCluster:
    if field_name in _FIELD_OVERRIDES:
        return _FIELD_OVERRIDES[field_name]

    lowered = field_name.lower()
    for cluster, keywords in _FIELD_KEYWORDS:
        if any(kw in lowered for kw in keywords):
            return cluster
    return OTHER
