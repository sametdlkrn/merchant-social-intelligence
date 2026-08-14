"""Mock RawStoreBundle fixtures — no real API key or network calls involved."""
from __future__ import annotations

from app.schemas.raw import RawBlueprint, RawStoreBundle, RawStoreDoctor, RawStoreRadar


def complete_high_integrity_bundle() -> RawStoreBundle:
    """A store with a complete Radar + Doctor + Blueprint profile."""
    return RawStoreBundle(
        store_id="store_001",
        domain="tiny-catalog-ads.example.com",
        radar=RawStoreRadar(
            domain="tiny-catalog-ads.example.com",
            country="US",
            category="Apparel",
            product_count=3,
            theme="Dawn",
            apps=["Klaviyo", "Judge.me", "PageFly"],
            currency="USD",
            email="hello@tiny-catalog-ads.example.com",
            social_accounts={"instagram": "handle", "tiktok": None},
            meta_ads={"active": True, "count": 240},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": False,
                "shipping_policy": False,
                "privacy_policy": True,
                "terms": False,
                "about": False,
                "faq": False,
            },
            contact_conversion={
                "contact_page": False,
                "email": True,
                "live_chat": False,
            },
            product_page={
                "video": True,
                "urgency": True,
                "benefits": True,
                "review_app": True,
                "photo_reviews": True,
                "rating": True,
            },
            technical_ux={
                "viewport": True,
                "sticky_cta": True,
                "scripts_count": 25,
            },
        ),
        blueprint=RawBlueprint(available=False),
    )


def incomplete_bundle() -> RawStoreBundle:
    """A store missing most Radar/Doctor data — should fail pilot eligibility."""
    return RawStoreBundle(
        store_id="store_002",
        domain="thin-data.example.com",
        radar=RawStoreRadar(domain="thin-data.example.com"),
        doctor=RawStoreDoctor(),
        blueprint=RawBlueprint(available=False),
    )


def blueprint_real_insight_bundle() -> RawStoreBundle:
    """
    Regression fixture for Graph Storyteller V2 (see
    tests/test_blueprint_real_insight_used.py):

        product_count = 54
        category = apparel
        strong_product_page = true
        blueprint_insight = "Weak trust layer"

    The Graph Story for this store must surface "Weak Trust Layer" as a
    real node/key insight — never a placeholder like
    "Blueprint Insight Available".
    """
    return RawStoreBundle(
        store_id="store_004",
        domain="agendawpassion.example.com",
        radar=RawStoreRadar(
            domain="agendawpassion.example.com",
            country="US",
            category="apparel",
            product_count=54,
            theme="Impulse",
            apps=["Klaviyo", "Judge.me"],
            currency="USD",
            email="hello@agendawpassion.example.com",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": False,
                "shipping_policy": False,
                "privacy_policy": False,
                "terms": True,
                "about": False,
                "faq": False,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": False},
            product_page={
                "video": True,
                "urgency": True,
                "benefits": True,
                "review_app": True,
                "photo_reviews": True,
                "rating": False,
            },
            technical_ux={"viewport": True, "sticky_cta": True},
        ),
        blueprint=RawBlueprint(available=True, insight="Weak trust layer"),
    )


def acmebabyco_com_bundle() -> RawStoreBundle:
    """
    Regression fixture for Graph Semantic Reasoning V3 (spec section 21).

        Blueprint: "Clarify product promise" (a RECOMMENDATION, not a diagnosis)
        StoreDoctor product_page: headline_clarity_score=0, gallery_image_count=0,
                                   has_product_video=false, has_product_gif=false
                                   -> Weak Product Page (all 4 signals absent)

    Expected: "Weak Product Page -> REQUIRES_ACTION -> Clarify Product Promise",
    optionally with "No Gallery Images -> SUPPORTS -> Weak Product Page". The
    recommendation must NEVER be treated as a diagnosis and must NEVER
    "indicate" a strength/weakness directly.
    """
    return RawStoreBundle(
        store_id="store_005",
        domain="acmebabyco.com",
        radar=RawStoreRadar(
            domain="acmebabyco.com",
            country="US",
            category="baby",
            product_count=40,
            theme="Dawn",
            apps=["Klaviyo", "Judge.me"],
            currency="USD",
            email="hello@acmebabyco.com",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": True,
                "shipping_policy": True,
                "privacy_policy": False,
                "terms": False,
                "about": True,
                "faq": False,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": False},
            product_page={
                "headline_clarity_score": 0,
                "gallery_image_count": 0,
                "has_product_video": False,
                "has_product_gif": False,
            },
            technical_ux={"viewport": True, "sticky_cta": True},
        ),
        blueprint=RawBlueprint(available=True, insight="Clarify product promise"),
    )


def cgawatches_com_bundle() -> RawStoreBundle:
    """
    Regression fixture for Graph Semantic Reasoning V3 (spec section 22).

        Blueprint: "Clarify product promise" (a RECOMMENDATION, not a diagnosis)
        StoreDoctor product_page: gallery_image_count=8, has_product_gif=true,
                                   has_product_page_faq=true, benefit_count=8
                                   -> Strong Product Page (all 4 signals present)

    Expected: evidence like "8 Gallery Images"/"Product Gif"/"Product Page Faq"/
    "8 Benefits" SUPPORTS Strong Product Page. "Clarify Product Promise" stays
    classified as RECOMMENDATION and is NEVER linked as
    "Clarify Product Promise -> INDICATES -> Strong Product Page" — since
    there's no evidenced messaging WEAKNESS/DIAGNOSIS to attach it to, it
    must stay out of the graph entirely and only appear in recommendations.
    """
    return RawStoreBundle(
        store_id="store_006",
        domain="cgawatches.com",
        radar=RawStoreRadar(
            domain="cgawatches.com",
            country="US",
            category="watches",
            product_count=85,
            theme="Impulse",
            apps=["Klaviyo", "Judge.me", "Loox"],
            currency="USD",
            email="hello@cgawatches.com",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": True,
                "shipping_policy": True,
                "privacy_policy": False,
                "terms": False,
                "about": True,
                "faq": False,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": False},
            product_page={
                "gallery_image_count": 8,
                "has_product_gif": True,
                "has_product_page_faq": True,
                "benefit_count": 8,
            },
            technical_ux={"viewport": True, "sticky_cta": True},
        ),
        blueprint=RawBlueprint(available=True, insight="Clarify product promise"),
    )


def bingeknitting_mx_bundle() -> RawStoreBundle:
    """
    Regression fixture for Graph Semantic Reasoning V3 (spec sections 10/29):
    a store with only weak/ambiguous signal — "72 Products"/"apparel" and
    nothing else clean enough to diagnose. Must come out OBSERVATION_ONLY:
    story_state=OBSERVATION_ONLY, headline=null, hook=null, key_insight=null,
    publishability=SKIP. Data is still complete enough to be pilot-eligible
    (>=70 completeness) so this genuinely exercises the "not enough signal"
    path rather than just failing pilot selection.
    """
    return RawStoreBundle(
        store_id="store_007",
        domain="bingeknitting.mx",
        radar=RawStoreRadar(
            domain="bingeknitting.mx",
            country="MX",
            category="apparel",
            product_count=72,
            theme="Dawn",
            apps=["Klaviyo"],
            currency="MXN",
            email="hello@bingeknitting.mx",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            # Every group is exactly half-present -> ratio 0.5, which is
            # squarely in the ambiguous middle band (neither >=2/3 nor
            # <=1/3), so classify_aggregate_ratio returns UNKNOWN and no
            # STRENGTH/WEAKNESS candidate is produced for either group --
            # while still giving doctor.signals real content so this store
            # clears pilot eligibility.
            policy_trust={
                "refund_policy": True,
                "shipping_policy": True,
                "privacy_policy": True,
                "terms": False,
                "about": False,
                "faq": False,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": False},
            product_page={
                "video": True,
                "urgency": True,
                "benefits": True,
                "review_app": False,
                "photo_reviews": False,
                "rating": False,
            },
            technical_ux={"viewport": True, "sticky_cta": False, "scripts_count": 8},
        ),
        blueprint=RawBlueprint(available=False),
    )


def bettymaewrote_com_bundle() -> RawStoreBundle:
    """
    Regression fixture for Story Intelligence V4 (spec sections 28/33): the
    only product_page signal this store has is a couple of near-universal,
    low-information fields (`product_title`, `product_headline` -- both
    present). There's no gallery/video/FAQ/benefit evidence, no Blueprint,
    no trust signal strong enough to pair into a contrast. The evidence
    ranker should score `product_title`/`product_headline` low (they're in
    evidence_ranker._LOW_VALUE_FIELD_HINTS), so even though the aggregate
    ratio nominally classifies as a weak "strength", the resulting story
    candidate should score too low on evidence_strength to be published.
    Expected: story_state=RELATIONSHIP_FOUND (a real, evidenced claim
    exists, just not a rich enough one), headline=null, hook=null,
    publishability=SKIP -- never a fabricated "Strong product page."
    headline. See tests/test_headline_only_for_story_found.py.
    """
    return RawStoreBundle(
        store_id="store_008",
        domain="bettymaewrote.com",
        radar=RawStoreRadar(
            domain="bettymaewrote.com",
            country="US",
            category="stationery",
            product_count=18,
            theme="Dawn",
            apps=["Klaviyo"],
            currency="USD",
            email="hello@bettymaewrote.com",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            product_page={
                "product_title": True,
                "product_headline": True,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": False},
            technical_ux={"viewport": True},
        ),
        blueprint=RawBlueprint(available=False),
    )


def storefrontnorth_ca_bundle() -> RawStoreBundle:
    """Diversity fixture: a genuine HIGH_TECH_STACK_UX_RISK pattern
    (high script count, no responsive viewport)."""
    return RawStoreBundle(
        store_id="store_009",
        domain="storefrontnorth.ca",
        radar=RawStoreRadar(
            domain="storefrontnorth.ca",
            country="CA",
            category="home",
            product_count=95,
            theme="Custom",
            apps=["Klaviyo", "Judge.me", "PageFly", "Bold", "ReCharge"],
            currency="CAD",
            email="hello@storefrontnorth.ca",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": True, "shipping_policy": True, "privacy_policy": True,
                "terms": False, "about": False, "faq": False,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": False},
            technical_ux={"viewport": False, "sticky_cta": False, "scripts_count": 34},
        ),
        blueprint=RawBlueprint(available=False),
    )


def luxeboutique_uk_bundle() -> RawStoreBundle:
    """Diversity fixture: strong social proof, weak trust layer -- a
    TRUST_GAP / STRONG_SOCIAL_PROOF_WEAK_CONTACT flavored story."""
    return RawStoreBundle(
        store_id="store_010",
        domain="luxeboutique.uk",
        radar=RawStoreRadar(
            domain="luxeboutique.uk",
            country="GB",
            category="fashion",
            product_count=210,
            theme="Prestige",
            apps=["Loox", "Klaviyo"],
            currency="GBP",
            email="hello@luxeboutique.uk",
            social_accounts={"instagram": "handle", "tiktok": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": False, "shipping_policy": False, "privacy_policy": False,
                "terms": False, "about": True, "faq": False,
            },
            contact_conversion={"contact_page": False, "email": True, "live_chat": False},
            product_page={"review_app": True, "photo_reviews": True, "rating": True},
            technical_ux={"viewport": True},
        ),
        blueprint=RawBlueprint(available=False),
    )


def quickcart_au_bundle() -> RawStoreBundle:
    """Diversity fixture: catalog anomaly -- very large catalog paired
    with active, heavy ad spend."""
    return RawStoreBundle(
        store_id="store_011",
        domain="quickcart.au",
        radar=RawStoreRadar(
            domain="quickcart.au",
            country="AU",
            category="general",
            product_count=4200,
            theme="Debut",
            apps=["Klaviyo", "Judge.me"],
            currency="AUD",
            email="hello@quickcart.au",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": True, "count": 180},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": True, "shipping_policy": True, "privacy_policy": True,
                "terms": True, "about": False, "faq": False,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": True},
            technical_ux={"viewport": True, "scripts_count": 12},
        ),
        blueprint=RawBlueprint(available=False),
    )


def cozycandles_de_bundle() -> RawStoreBundle:
    """Diversity fixture: a Blueprint-derived RISK/OPPORTUNITY-flavored
    diagnosis alongside a real, evidenced trust weakness."""
    return RawStoreBundle(
        store_id="store_012",
        domain="cozycandles.de",
        radar=RawStoreRadar(
            domain="cozycandles.de",
            country="DE",
            category="home fragrance",
            product_count=32,
            theme="Dawn",
            apps=["Klaviyo"],
            currency="EUR",
            email="hello@cozycandles.de",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": False, "shipping_policy": False, "privacy_policy": False,
                "terms": False, "about": False, "faq": True,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": False},
            technical_ux={"viewport": True},
        ),
        blueprint=RawBlueprint(available=True, insight="Checkout abandonment risk from missing urgency messaging"),
    )


def high_trust_low_social_bundle() -> RawStoreBundle:
    return RawStoreBundle(
        store_id="store_003",
        domain="trusted-quiet.example.com",
        radar=RawStoreRadar(
            domain="trusted-quiet.example.com",
            country="DE",
            category="Home Goods",
            product_count=120,
            theme="Impulse",
            apps=["Klaviyo"],
            currency="EUR",
            email="support@trusted-quiet.example.com",
            social_accounts={"instagram": None},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": True,
                "shipping_policy": True,
                "privacy_policy": True,
                "terms": True,
                "about": True,
                "faq": True,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": True},
            product_page={"video": False, "urgency": False, "benefits": True, "review_app": True},
            technical_ux={"viewport": True},
        ),
        blueprint=RawBlueprint(available=True, recommendations=[{"tip": "Add urgency messaging"}]),
    )


def soulfireclothing_com_bundle() -> RawStoreBundle:
    """
    Regression fixture for Story Polish V5 (spec section 31): a real
    content-rich product page --
        gallery_image_count=23, benefit_count=12, has_product_page_faq=true,
        benefit_quality_score=82
    -- which should discover MEDIA_RICH_PRODUCT_PAGE / FAQ_BENEFITS_MEDIA_COMBO
    and compress into "Rich Product Content" -> SUPPORTS -> "Strong Product
    Page", same as cgawatches.com. The Blueprint-sourced "Strong trust
    layer" diagnosis is a second, independent meaningful candidate (not
    itself the story) whose only purpose is letting this fixture clear the
    STORY_FOUND bar (2+ meaningful candidates + 1+ edge) so the PATTERN
    archetype copy engine (app/content/archetype_copy.py) actually
    generates a headline/hook for the regression comparison -- V5's ask is
    that the headline reflect the real pattern ("23 images. 12 benefits...")
    rather than the old generic "Strong product page."
    """
    return RawStoreBundle(
        store_id="store_012",
        domain="soulfireclothing.com",
        radar=RawStoreRadar(
            domain="soulfireclothing.com",
            country="US",
            category="apparel",
            product_count=64,
            theme="Dawn",
            apps=["Klaviyo", "Judge.me"],
            currency="USD",
            email="hello@soulfireclothing.com",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            # Deliberately ambiguous (3/6 present -> ratio 0.5) so no
            # doctor-derived trust candidate competes with the Blueprint one.
            policy_trust={
                "refund_policy": True,
                "shipping_policy": False,
                "privacy_policy": True,
                "terms": False,
                "about": True,
                "faq": False,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": False},
            product_page={
                "gallery_image_count": 23,
                "benefit_count": 12,
                "has_product_page_faq": True,
                "benefit_quality_score": 82,
            },
            technical_ux={"viewport": True, "sticky_cta": True},
        ),
        blueprint=RawBlueprint(available=True, insight="Strong trust layer"),
    )


def dromedairy_us_bundle() -> RawStoreBundle:
    """
    Regression fixture for Story Polish V5 (spec section 32): a store whose
    real signal is a weak trust layer (most policy_trust signals absent),
    while a SEPARATE, unrelated WEAK_MESSAGE_LOW_MEDIA pattern is also
    discoverable from its thin product_page signals. The two must not be
    conflated -- WEAK_MESSAGE_LOW_MEDIA is semantically about
    PRODUCT_MEDIA/MESSAGE_CLARITY, not about TRUST, so
    app/scoring/pattern_alignment.py should score it too low to become
    `primary_pattern` for a trust-anchored winning story (`primary_pattern`
    staying null is the correct, preferred V5 outcome here -- spec section
    5). Every renderer (markdown included) must keep edge direction as
    `No Refund Policy -> SUPPORTS -> Weak Trust Layer`, never inverted.
    """
    return RawStoreBundle(
        store_id="store_013",
        domain="dromedairy.us",
        radar=RawStoreRadar(
            domain="dromedairy.us",
            country="US",
            category="food",
            product_count=48,
            theme="Dawn",
            apps=["Klaviyo"],
            currency="USD",
            email="hello@dromedairy.us",
            social_accounts={"instagram": "handle"},
            meta_ads={"active": False},
            shopify_verified=True,
            product_verification={"verified": True},
        ),
        doctor=RawStoreDoctor(
            policy_trust={
                "refund_policy": False,
                "shipping_policy": False,
                "privacy_policy": False,
                "terms": False,
                "about": True,
                "faq": False,
            },
            contact_conversion={"contact_page": True, "email": True, "live_chat": False},
            # video/benefits absent (PRODUCT_MEDIA cluster) + headline_clarity_score
            # absent (MESSAGE_CLARITY cluster) still triggers the
            # WEAK_MESSAGE_LOW_MEDIA multi-evidence pattern (spec section 32),
            # but urgency/rating/review_app/photo_reviews are left present so
            # the AGGREGATE product_page ratio (4/7) lands in the ambiguous
            # band and never produces a competing weak_product_page
            # candidate -- the only real WEAKNESS-eligible story here is
            # weak_trust_layer, so a reader can unambiguously check that an
            # unrelated (PRODUCT_MEDIA/MESSAGE_CLARITY) discovered pattern
            # does NOT get selected as primary_pattern for a TRUST story.
            product_page={
                "video": False,
                "benefits": False,
                "headline_clarity_score": 0,
                "urgency": True,
                "rating": True,
                "review_app": True,
                "photo_reviews": True,
            },
            technical_ux={"viewport": True, "sticky_cta": False},
        ),
        blueprint=RawBlueprint(available=False),
    )
