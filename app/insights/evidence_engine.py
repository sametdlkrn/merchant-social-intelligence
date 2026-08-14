"""
Evidence engine — builds the candidate pool for Graph Story V3.

Core rule (project-wide, non-negotiable): DO NOT SAY DATA EXISTS, SAY WHAT
THE DATA MEANS. This module never emits a "X available" / "X data present"
candidate. Every candidate is a real, meaningful claim about the store,
backed by concrete evidence facts (never metadata like node_count), and is
classified into a `SemanticType` — never a blanket DIAGNOSED (see
app/insights/blueprint_classifier.py and
app/insights/storedoctor_classifier.py).

V3 change from V2: Blueprint text is classified BEFORE it becomes a
candidate, so a recommendation ("Clarify product promise") can never be
mistaken for a diagnosis. Doctor-derived and Blueprint-derived diagnoses
for the same "dimension" (trust, product_page, ...) are built as
independent candidates rather than one silently overriding the other, so
app/insights/contradiction_detector.py can compare them.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.insights.blueprint_classifier import classify as classify_blueprint
from app.insights.storedoctor_classifier import classify_aggregate_ratio
from app.schemas.insight import EvidenceItem, PatternMatch, SemanticType
from app.schemas.store import NormalizedStore

TRUST_SIGNAL_NAMES = ["refund_policy", "shipping_policy", "privacy_policy", "terms", "about", "faq"]
PRODUCT_PAGE_SIGNAL_NAMES = ["video", "urgency", "benefits", "review_app", "photo_reviews", "rating"]
# Note: candidate builders use ALL signals in a StoreDoctor group (not just
# the names above) so real-world field names (gallery_image_count,
# has_product_video, benefit_count, ...) are picked up too — the lists
# above are kept only as illustrative documentation of common names.

# Valence by candidate `kind` — used by the key-insight ranker and the
# headline generator to tell "the good side" from "the gap" of a contrast.
# A gap/risk (-1) is what makes a story worth publishing, not the strength
# that merely sets it up — see ranker.py's problem bonus.
_NEGATIVE_KINDS = {"weak_trust_layer", "weak_product_page", "possible_conversion_friction"}
_POSITIVE_KINDS = {"strong_trust_layer", "strong_product_page", "photo_reviews", "high_ad_activity"}

# Topic keywords used to link a RECOMMENDATION to the diagnosis/weakness it
# is actually about (app/graph/relationship_engine.py). Kept here so both
# the candidate builders and the relationship engine share one vocabulary.
TOPIC_KEYWORDS: dict[str, tuple[str, ...]] = {
    "product_page": ("product", "page", "gallery", "image", "video", "promise", "message", "messaging", "clarity", "benefit", "description"),
    "trust": ("trust", "policy", "refund", "privacy", "faq", "about"),
    "conversion": ("cta", "checkout", "conversion", "cart", "button"),
    "technical_ux": ("mobile", "speed", "performance", "load", "script"),
}

KIND_TOPIC: dict[str, str] = {
    "weak_product_page": "product_page",
    "strong_product_page": "product_page",
    "weak_trust_layer": "trust",
    "strong_trust_layer": "trust",
}


def infer_topic(text: str) -> str | None:
    lowered = text.lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            return topic
    return None


def valence(kind: str) -> int:
    if kind in _NEGATIVE_KINDS:
        return -1
    if kind in _POSITIVE_KINDS:
        return 1
    return 0


_NEGATIVE_LABEL_HINTS = ("weak", "low", "poor", "missing", "lacking", "gap", "friction")
_POSITIVE_LABEL_HINTS = ("strong", "high", "solid", "excellent", "robust")


def effective_valence(candidate: "StoryCandidate") -> int:
    """
    Best-effort +1/-1/0 valence for a candidate, used by
    app/graph/contrast_engine.py and app/insights/contradiction_detector.py.
    Falls back through: known `kind` table -> `semantic_type` (STRENGTH/
    WEAKNESS) -> keyword scan of the label. This lets a Blueprint-derived
    DIAGNOSIS like "Weak product messaging" still register as negative even
    though its `kind` isn't in the static valence table.
    """
    v = valence(candidate.kind)
    if v != 0:
        return v
    if candidate.semantic_type == SemanticType.STRENGTH:
        return 1
    if candidate.semantic_type == SemanticType.WEAKNESS:
        return -1
    if candidate.semantic_type in (SemanticType.DIAGNOSIS, SemanticType.DERIVED):
        lowered = candidate.label.lower()
        if any(hint in lowered for hint in _NEGATIVE_LABEL_HINTS):
            return -1
        if any(hint in lowered for hint in _POSITIVE_LABEL_HINTS):
            return 1
        # A derived node with no explicit negative/positive hint in its
        # label (e.g. "Rich Product Content") is a compression of
        # corroborating positive evidence by construction -- see
        # app/graph/story_candidates.py's multi-evidence compression,
        # which only fires on STRENGTH-side clusters this round.
        if candidate.semantic_type == SemanticType.DERIVED:
            return 1
    return 0


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_") or "blueprint_text"


def humanize_field(field: str, value: object) -> str:
    """
    Turns a raw evidence field name + value into a human-readable label for
    a promoted "supporting evidence" node (spec section 7), e.g.
    ("gallery_image_count", 8) -> "8 Gallery Images",
    ("has_product_video", True) -> "Product Video",
    ("review_app", True) -> "Review App",
    ("gallery_image_count", 0) -> "No Gallery Images",
    ("has_product_video", False) -> "No Product Video",
    ("refund_policy", False) -> "No Refund Policy" (V5 grammar polish, spec
    section 37 -- a boolean field's falsy label stays SINGULAR; only a
    "_count" field pluralizes, and does so with correct English grammar via
    app/insights/label_grammar.py, e.g. "Policy" -> "Policies", never the
    old "Policys").
    """
    from app.insights.label_grammar import pluralize_phrase

    name = field
    if name.startswith("has_"):
        name = name[len("has_"):]
    is_count = name.endswith("_count")
    if is_count:
        name = name[: -len("_count")]
    words = name.replace("_", " ").strip().title()

    is_falsy = value is False or value == 0
    if is_falsy:
        if is_count:
            return f"No {pluralize_phrase(words)}"
        return f"No {words}"
    if is_count and isinstance(value, (int, float)):
        return f"{int(value)} {pluralize_phrase(words)}"
    return words or field


@dataclass
class EvidenceFact:
    field: str
    value: object
    source: str

    def to_item(self, supports: str | None = None) -> EvidenceItem:
        return EvidenceItem(field=self.field, value=self.value, source=self.source, supports=supports)


@dataclass
class StoryCandidate:
    """An internal, pre-selection representation of a possible Graph Story node."""

    id: str
    kind: str  # semantic slug used by relationship_engine / contrast_engine lookup tables
    label: str
    source: str
    semantic_type: SemanticType
    evidence: list[EvidenceFact] = field(default_factory=list)
    dimension: str | None = None  # "trust" / "product_page" / ... for contradiction detection

    # V4 multi-evidence compression (spec sections 16-17): set when this
    # candidate is a DERIVED node built from several corroborating facts
    # rather than a single StoreDoctor/Blueprint claim.
    derived: bool = False
    derived_from: list[str] = field(default_factory=list)

    # Node-selection dimensions (0-1), see app/graph/story_builder.py
    anomaly_strength: float = 0.0
    diagnostic_importance: float = 0.0
    pattern_relevance: float = 0.0
    social_relevance: float = 0.0
    confidence: float = 0.0

    # Key-insight-ranking-only dimension (0-1), see app/insights/ranker.py
    novelty: float = 0.0

    # Filled in later by relationship_engine, once contrast pairs are known.
    contrast_strength: float = 0.0

    @property
    def evidence_quality(self) -> float:
        """0-1: more concrete evidence facts => a more defensible claim."""
        if not self.evidence:
            return 0.0
        return min(len(self.evidence) / 3, 1.0)

    # alias used by the key-insight ranker's vocabulary (section 7 of the spec)
    @property
    def evidence_strength(self) -> float:
        return self.evidence_quality


def _rank_and_suppress_facts(facts: list[EvidenceFact], *, confidence: float) -> list[EvidenceFact]:
    """
    V4 evidence ranking (spec sections 1-3): instead of taking the first
    N facts in dict-insertion order, score every fact for real diagnostic/
    social value and keep the best ones, capped per semantic_evidence_cluster
    so near-duplicate claims (product_title / product_headline / ...) don't
    crowd out a genuinely informative one (gallery_image_count=8, ...).
    Deferred import: app.insights.evidence_ranker imports EvidenceFact from
    this module, so importing it at module load time would be circular.
    """
    if not facts:
        return []
    from app.insights.evidence_ranker import rank_and_suppress

    ranked = rank_and_suppress(facts, confidence=confidence)
    return [r.fact for r in ranked]


def _product_count_candidate(store: NormalizedStore) -> StoryCandidate | None:
    count = store.radar.product_count
    if count is None:
        return None
    if count <= 10:
        anomaly = 0.9
    elif count >= 500:
        anomaly = 0.7
    else:
        anomaly = 0.2
    return StoryCandidate(
        id="product_count",
        kind="product_count",
        label=f"{count} Products",
        source="StoreRadar",
        semantic_type=SemanticType.OBSERVED,
        evidence=[EvidenceFact("product_count", count, "StoreRadar")],
        anomaly_strength=anomaly,
        diagnostic_importance=0.2,
        social_relevance=0.5,
        confidence=1.0,
        novelty=0.3,
    )


def _ad_activity_candidate(store: NormalizedStore) -> StoryCandidate | None:
    if not store.radar.ads_active:
        return None
    count = store.radar.ads_count
    label = f"High Ad Activity ({count})" if count else "Active Ad Campaigns"
    anomaly = 0.8 if (count or 0) >= 50 else 0.5
    return StoryCandidate(
        id="ad_activity",
        kind="high_ad_activity",
        label=label,
        source="StoreRadar",
        semantic_type=SemanticType.OBSERVED,
        evidence=[
            EvidenceFact("ads_active", True, "StoreRadar"),
            *([EvidenceFact("ads_count", count, "StoreRadar")] if count is not None else []),
        ],
        anomaly_strength=anomaly,
        diagnostic_importance=0.3,
        social_relevance=0.7,
        confidence=1.0,
        novelty=0.5,
    )


def _category_candidate(store: NormalizedStore) -> StoryCandidate | None:
    if not store.radar.category:
        return None
    return StoryCandidate(
        id="category",
        kind="category",
        label=store.radar.category,
        source="StoreRadar",
        semantic_type=SemanticType.CATEGORY,
        evidence=[EvidenceFact("category", store.radar.category, "StoreRadar")],
        anomaly_strength=0.05,
        diagnostic_importance=0.1,
        social_relevance=0.2,
        confidence=1.0,
        novelty=0.1,
    )


def _product_page_candidate(store: NormalizedStore) -> StoryCandidate | None:
    all_signals = store.doctor.group("product_page")
    # V5 spec sections 35-36: a signal we never measured (`present is None`,
    # MISSING_DATA) must not count as either "present" or "absent" evidence
    # -- it's simply excluded from the ratio and never promoted as a
    # negative-evidence node. Only OBSERVED_ABSENCE (present=False, a real
    # measured falsy value) may back a WEAKNESS claim.
    signals = [s for s in all_signals if s.present is not None]
    if not signals:
        return None
    present = [s for s in signals if s.present]
    ratio = len(present) / len(signals)
    semantic_type, confidence = classify_aggregate_ratio(ratio)
    if semantic_type == SemanticType.UNKNOWN:
        return None  # not a clean enough signal to make a confident claim

    if semantic_type == SemanticType.STRENGTH:
        label, kind = "Strong Product Page", "strong_product_page"
        evidence_source = present
    else:
        label, kind = "Weak Product Page", "weak_product_page"
        evidence_source = [s for s in signals if not s.present]

    facts = [EvidenceFact(s.name, s.value, "StoreDoctor") for s in evidence_source]
    ranked_evidence = _rank_and_suppress_facts(facts, confidence=confidence)

    return StoryCandidate(
        id=kind,
        kind=kind,
        label=label,
        source="StoreDoctor",
        semantic_type=semantic_type,
        dimension="product_page",
        evidence=ranked_evidence,
        anomaly_strength=0.3,
        diagnostic_importance=0.8 if semantic_type == SemanticType.STRENGTH else 0.85,
        social_relevance=0.6,
        confidence=confidence,
        novelty=0.4,
    )


def _doctor_trust_candidate(store: NormalizedStore) -> StoryCandidate | None:
    all_trust_signals = store.doctor.group("policy_trust")
    # See _product_page_candidate above -- MISSING_DATA (present=None)
    # signals are excluded entirely, never counted as OBSERVED_ABSENCE.
    trust_signals = [s for s in all_trust_signals if s.present is not None]
    if not trust_signals:
        return None
    present = [s for s in trust_signals if s.present]
    ratio = len(present) / len(trust_signals)
    semantic_type, confidence = classify_aggregate_ratio(ratio)
    if semantic_type == SemanticType.UNKNOWN:
        return None

    if semantic_type == SemanticType.STRENGTH:
        label, kind = "Strong Trust Layer", "strong_trust_layer"
        evidence_source = present
    else:
        label, kind = "Weak Trust Layer", "weak_trust_layer"
        evidence_source = [s for s in trust_signals if not s.present]

    facts = [EvidenceFact(s.name, s.value, "StoreDoctor") for s in evidence_source]
    ranked_evidence = _rank_and_suppress_facts(facts, confidence=confidence)

    return StoryCandidate(
        id=kind,
        kind=kind,
        label=label,
        source="StoreDoctor",
        semantic_type=semantic_type,
        dimension="trust",
        evidence=ranked_evidence,
        anomaly_strength=0.6,
        diagnostic_importance=0.85 if semantic_type == SemanticType.WEAKNESS else 0.5,
        social_relevance=0.65 if semantic_type == SemanticType.WEAKNESS else 0.4,
        confidence=confidence,
        novelty=0.5 if semantic_type == SemanticType.WEAKNESS else 0.3,
    )


def _blueprint_candidates(store: NormalizedStore) -> list[StoryCandidate]:
    """
    Classifies Blueprint's real text via app/insights/blueprint_classifier.py
    BEFORE deciding what kind of candidate (if any) it becomes. Never
    produces a placeholder "Blueprint Insight Available" candidate, and
    never mislabels a recommendation as a diagnosis.
    """
    text = (store.blueprint.insight or "").strip()
    if not store.blueprint.blueprint_available or not text:
        return []

    classification = classify_blueprint(text)
    label = text[0].upper() + text[1:]
    slug = _slugify(text)
    topic = infer_topic(text)
    fact = EvidenceFact("blueprint_insight", text, "Blueprint")

    if classification.semantic_type == SemanticType.RECOMMENDATION:
        return [
            StoryCandidate(
                id=f"recommendation:{slug}",
                kind=f"recommendation:{slug}",
                label=label,
                source="Blueprint",
                semantic_type=SemanticType.RECOMMENDATION,
                dimension=topic,
                evidence=[fact],
                anomaly_strength=0.3,
                diagnostic_importance=0.3,
                social_relevance=0.5,
                confidence=classification.confidence,
                novelty=0.5,
            )
        ]

    if classification.semantic_type == SemanticType.DIAGNOSIS and topic == "trust":
        lowered = text.lower()
        if any(kw in lowered for kw in ("weak", "low", "poor")):
            kind, label_out = "weak_trust_layer", "Weak trust layer"
            dim_semantic = SemanticType.DIAGNOSIS
        elif any(kw in lowered for kw in ("strong", "high", "solid")):
            kind, label_out = "strong_trust_layer", "Strong trust layer"
            dim_semantic = SemanticType.DIAGNOSIS
        else:
            kind, label_out, dim_semantic = f"blueprint_diagnosis:{slug}", label, SemanticType.DIAGNOSIS
        return [
            StoryCandidate(
                # NOTE: `id` is always prefixed "blueprint:" here, even for the
                # weak_/strong_ trust_layer kinds, because a StoreDoctor-derived
                # candidate for the same dimension may independently produce a
                # candidate with kind=="weak_trust_layer"/"strong_trust_layer"
                # too (see _doctor_trust_candidate) -- both are kept as SEPARATE
                # candidates (spec: doctor- and blueprint-derived diagnoses for
                # the same dimension must not be merged), so they need distinct
                # ids. `kind` intentionally stays the same for both so
                # topic/relationship lookups elsewhere ("kind == weak_trust_layer")
                # still recognize either source as being about the same claim.
                id=f"blueprint:{kind}",
                kind=kind,
                label=label_out if kind.startswith(("weak_", "strong_")) else label,
                source="Blueprint",
                semantic_type=dim_semantic,
                dimension="trust",
                evidence=[fact],
                anomaly_strength=0.6,
                diagnostic_importance=0.9,
                social_relevance=0.7,
                confidence=classification.confidence,
                novelty=0.6,
            )
        ]

    if classification.semantic_type in (SemanticType.DIAGNOSIS, SemanticType.RISK, SemanticType.OPPORTUNITY, SemanticType.PATTERN):
        return [
            StoryCandidate(
                id=f"blueprint:{slug}",
                kind=f"blueprint:{slug}",
                label=label,
                source="Blueprint",
                semantic_type=classification.semantic_type,
                dimension=topic,
                evidence=[fact],
                anomaly_strength=0.5,
                diagnostic_importance=0.7,
                social_relevance=0.6,
                confidence=classification.confidence,
                novelty=0.6,
            )
        ]

    # UNKNOWN: still surfaced (never silently discarded) but excluded from
    # key_insight eligibility by its semantic_type, and scored low so it
    # rarely makes the top-K graph nodes.
    return [
        StoryCandidate(
            id=f"blueprint:{slug}",
            kind=f"blueprint:{slug}",
            label=label,
            source="Blueprint",
            semantic_type=SemanticType.UNKNOWN,
            dimension=topic,
            evidence=[fact],
            anomaly_strength=0.2,
            diagnostic_importance=0.2,
            social_relevance=0.2,
            confidence=classification.confidence,
            novelty=0.3,
        )
    ]


def _photo_reviews_candidate(store: NormalizedStore) -> StoryCandidate | None:
    signal = store.doctor.get("photo_reviews")
    if not signal or not signal.present:
        return None
    return StoryCandidate(
        id="photo_reviews",
        kind="photo_reviews",
        label="Photo Reviews",
        source="StoreDoctor",
        semantic_type=SemanticType.OBSERVED,
        evidence=[EvidenceFact("photo_reviews", True, "StoreDoctor")],
        anomaly_strength=0.2,
        diagnostic_importance=0.3,
        social_relevance=0.5,
        confidence=1.0,
        novelty=0.4,
    )


def _conversion_friction_candidate(candidates_so_far: list[StoryCandidate]) -> StoryCandidate | None:
    """
    INFERENCE: only produced when a weak_trust_layer candidate is already
    evidenced — an inference always needs supporting evidence.
    """
    trust = next((c for c in candidates_so_far if c.kind == "weak_trust_layer"), None)
    if trust is None or not trust.evidence:
        return None
    return StoryCandidate(
        id="possible_conversion_friction",
        kind="possible_conversion_friction",
        label="Possible Conversion Friction",
        source="Inference",
        semantic_type=SemanticType.INFERENCE,
        evidence=list(trust.evidence),
        anomaly_strength=trust.anomaly_strength * 0.7,
        diagnostic_importance=0.5,
        social_relevance=0.5,
        confidence=round(trust.confidence * 0.65, 2),
        novelty=0.55,
    )


def _pattern_candidate(pattern: PatternMatch) -> StoryCandidate:
    return StoryCandidate(
        id=f"pattern:{pattern.id}",
        kind=f"pattern:{pattern.id}",
        label=pattern.title,
        source="PatternEngine",
        semantic_type=SemanticType.PATTERN,
        evidence=[EvidenceFact(f"pattern.{pattern.id}", ev, "PatternEngine") for ev in pattern.evidence[:4]],
        anomaly_strength=round(pattern.confidence, 2),
        diagnostic_importance=0.4,
        pattern_relevance=round(pattern.social_relevance, 2),
        social_relevance=round(pattern.social_relevance, 2),
        confidence=round(pattern.confidence, 2),
        novelty=0.5,
    )


def build_candidates(store: NormalizedStore, patterns: list[PatternMatch]) -> list[StoryCandidate]:
    """
    Builds the full candidate pool for this store. Returns only candidates
    that carry real evidence — anything without evidence is dropped
    (NO EVIDENCE -> NO CLAIM). Doctor-derived and Blueprint-derived
    diagnoses for the same dimension are kept as SEPARATE candidates (not
    merged) so app/insights/contradiction_detector.py can compare them;
    app/graph/story_builder.py resolves which one actually makes the graph.
    """
    candidates: list[StoryCandidate] = []

    for builder in (_product_count_candidate, _ad_activity_candidate, _category_candidate, _product_page_candidate):
        candidate = builder(store)
        if candidate is not None:
            candidates.append(candidate)

    doctor_trust = _doctor_trust_candidate(store)
    if doctor_trust is not None:
        candidates.append(doctor_trust)

    candidates.extend(_blueprint_candidates(store))

    photo_reviews_candidate = _photo_reviews_candidate(store)
    if photo_reviews_candidate is not None:
        candidates.append(photo_reviews_candidate)

    inferred = _conversion_friction_candidate(candidates)
    if inferred is not None:
        candidates.append(inferred)

    for pattern in patterns:
        candidates.append(_pattern_candidate(pattern))

    return [c for c in candidates if c.evidence]
