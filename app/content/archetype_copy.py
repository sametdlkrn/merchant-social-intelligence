"""
Archetype-Aware Copy Engine (V5 spec sections 7-13, 33).

Replaces the old generic headline/hook generator's "one shape fits every
story" behavior. A `PATTERN` story ("23 images. 12 benefits. One
content-rich product page.") should not read like a `TRUST_GAP` story
("The storefront has a trust gap."), and neither should ever get the OLD
generic negative filler line ("The data points to a specific, fixable
gap...") regardless of whether the underlying story is actually positive.

Rules enforced here:
  * every headline/hook is built ONLY from real data already on the winning
    StoryCandidateGraph (key_insight label, primary_pattern id, top
    evidence facts, story tension) -- never a new, uninvestigated claim.
  * `copy_evidence_refs` records exactly which raw facts/pattern backed the
    copy that was generated, for internal/debug traceability (spec section
    12) -- never required in public output.
  * template choice is deterministic: the story's own fingerprint (already
    stable/reproducible, see generate_story_fingerprint_v2) selects which
    template in a family is used, via a plain hash -- never random, so
    re-running the same story produces the same copy (spec section 13).
  * positive-archetype families (PATTERN, STRENGTH_PROOF, OPPORTUNITY,
    PRODUCT_EXPERIENCE) never fall back to generic negative language like
    "gap" / "weakness" / "problem" / "fixable gap" (spec section 33) -- a
    runtime guard double-checks this at the end of generation.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from app.insights.label_grammar import pluralize_phrase

_BANNED_NEGATIVE_WORDS = ("gap", "weakness", "problem", "fixable")

# Archetypes whose story is inherently a positive/strength-flavored claim --
# these must never fall back to the old generic negative hook line.
_POSITIVE_ARCHETYPES = {"PATTERN", "STRENGTH_PROOF", "OPPORTUNITY", "PRODUCT_EXPERIENCE"}

_SAFE_POSITIVE_HOOK = "The signal is real, and the evidence backs it up."

_PATTERN_LABELS = {
    "MEDIA_RICH_PRODUCT_PAGE": "content-rich product page",
    "CONTENT_RICH_BUT_MESSAGE_WEAK": "content-rich, message-light product page",
    "STRONG_PRODUCT_PAGE_LOW_TRUST": "strong page, thin trust layer combo",
    "HIGH_CATALOG_LOW_PRODUCT_EXPERIENCE": "large catalog, thin product experience",
    "FAQ_BENEFITS_MEDIA_COMBO": "content-rich product page",
    "WEAK_MESSAGE_LOW_MEDIA": "weak-message, low-media combo",
    "STRONG_SOCIAL_PROOF_WEAK_CONTACT": "strong social proof, weak contact combo",
    "HIGH_TECH_STACK_UX_RISK": "heavy tech stack, UX-risk combo",
}


def _pattern_label(pattern_id: str) -> str:
    return _PATTERN_LABELS.get(pattern_id, pattern_id.replace("_", " ").lower())


def _sentence_case(label: str) -> str:
    label = (label or "").strip()
    if not label:
        return label
    return label[0].upper() + label[1:].lower()


_SKIP_SIGNAL_KEYWORDS = ("score",)  # e.g. benefit_quality_score -- not a clean "N thing" phrase


def _signal_phrase(fact) -> str | None:
    """
    Turns a raw evidence fact into a short, lowercase copy phrase, e.g.
    ("gallery_image_count", 23) -> "23 gallery images",
    ("benefit_count", 12) -> "12 benefits",
    ("has_product_page_faq", True) -> "product page faq".
    Returns None for facts that don't make a clean, evidence-safe phrase
    (falsy booleans/zero counts say nothing positive; *_score fields read
    awkwardly as a bare "N ... score" phrase).
    """
    field_name = fact.field
    value = fact.value
    if any(kw in field_name.lower() for kw in _SKIP_SIGNAL_KEYWORDS):
        return None
    name = field_name
    if name.startswith("has_"):
        name = name[4:]
    if name.endswith("_count"):
        name = name[: -len("_count")]
    words = name.replace("_", " ").strip().lower()
    if isinstance(value, bool):
        return words if value else None
    if isinstance(value, (int, float)):
        if value <= 0:
            return None
        plural = pluralize_phrase(words) if int(value) != 1 else words
        return f"{int(value)} {plural}"
    return None


def _top_signals(winner, limit: int = 3) -> list[tuple[str, object]]:
    """Returns (phrase, fact) pairs for the winning story's evidence facts
    that produce a clean copy phrase, in node order, deduplicated."""
    out: list[tuple[str, object]] = []
    seen: set[str] = set()
    for node in winner.nodes:
        for fact in node.evidence:
            phrase = _signal_phrase(fact)
            if phrase and phrase not in seen:
                seen.add(phrase)
                out.append((phrase, fact))
            if len(out) >= limit:
                return out
    return out


def _template_index(fingerprint: str, n: int) -> int:
    if n <= 1 or not fingerprint:
        return 0
    digest = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()
    return int(digest, 16) % n


@dataclass
class ArchetypeCopyResult:
    headline: str | None
    hook: str | None
    copy_evidence_refs: list[str] = field(default_factory=list)


def _refs_for_facts(facts) -> list[str]:
    return [f"{f.source}.{f.field}" for f in facts]


def _refs_for_node(node) -> list[str]:
    return _refs_for_facts(node.evidence) if node is not None else []


def _dedup(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _copy_for_pattern(winner, primary_pattern: dict | None, fingerprint: str) -> ArchetypeCopyResult:
    pattern_id = primary_pattern["pattern_id"] if primary_pattern else None
    label = _pattern_label(pattern_id) if pattern_id else winner.primary.label.lower()
    signals = _top_signals(winner, limit=3)
    refs = _refs_for_node(winner.primary)
    if pattern_id:
        refs.append(f"Pattern.{pattern_id}")

    if len(signals) >= 2:
        s1, s2 = signals[0][0], signals[1][0]
        refs += _refs_for_facts([signals[0][1], signals[1][1]])
        templates = [
            f"{s1.capitalize()}. {s2.capitalize()}. One {label}.",
            f"What {label} looks like.",
            f"{_sentence_case(label)}: {s1} + {s2}.",
        ]
    else:
        templates = [f"What {label} looks like.", f"{_sentence_case(label)}."]

    headline = templates[_template_index(fingerprint, len(templates))]

    if len(signals) >= 3:
        hook = f"{signals[0][0].capitalize()}, {signals[1][0]} and {signals[2][0]} all point in the same direction."
        refs += _refs_for_facts([f for _, f in signals])
    elif len(signals) >= 2:
        hook = f"{signals[0][0].capitalize()} and {signals[1][0]} tell the same story."
    else:
        hook = _SAFE_POSITIVE_HOOK

    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(refs))


def _copy_for_trust_gap(winner, fingerprint: str) -> ArchetypeCopyResult:
    signals = _top_signals(winner, limit=2)
    refs = _refs_for_node(winner.primary)
    templates = ["The storefront has a trust gap."]
    if len(signals) >= 2:
        s1, s2 = signals[0][0], signals[1][0]
        refs += _refs_for_facts([signals[0][1], signals[1][1]])
        templates.append(f"No {s1}. No {s2}. A weak trust layer.")
    headline = templates[_template_index(fingerprint, len(templates))]
    hook = "The product may be there, but the trust infrastructure is still thin."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(refs))


def _copy_for_conversion_gap(winner, fingerprint: str) -> ArchetypeCopyResult:
    refs = _refs_for_node(winner.primary)
    signals = _top_signals(winner, limit=2)
    templates = ["The storefront has a conversion gap."]
    if signals:
        refs += _refs_for_facts([f for _, f in signals])
        templates.append(f"{_sentence_case(winner.primary.label)}.")
    headline = templates[_template_index(fingerprint, len(templates))]
    hook = "People get close, but something in the path to checkout is holding them back."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(refs))


def _copy_for_product_experience(winner, fingerprint: str) -> ArchetypeCopyResult:
    signals = _top_signals(winner, limit=2)
    refs = _refs_for_node(winner.primary)
    if len(signals) >= 2:
        s1, s2 = signals[0][0], signals[1][0]
        refs += _refs_for_facts([signals[0][1], signals[1][1]])
        templates = [
            f"{s1.capitalize()}. {s2.capitalize()}. A rich product experience.",
            "What a rich product experience looks like.",
        ]
    else:
        templates = ["A rich product experience, backed by real signal."]
    headline = templates[_template_index(fingerprint, len(templates))]
    hook = "The product page is carrying real, corroborated signal -- not just one lucky field."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(refs))


def _copy_for_strength_proof(key_insight, fingerprint: str) -> ArchetypeCopyResult:
    label = key_insight.label
    templates = [f"{_sentence_case(label)}.", f"What a {label.lower()} looks like."]
    headline = templates[_template_index(fingerprint, len(templates))]
    hook = "The signals line up: this is a genuine strength, not a fluke."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(_refs_for_node(key_insight)))


def _copy_for_weakness_diagnosis(key_insight, fingerprint: str) -> ArchetypeCopyResult:
    label = key_insight.label
    templates = [f"{_sentence_case(label)}.", f"There's a real gap here: {label.lower()}."]
    headline = templates[_template_index(fingerprint, len(templates))]
    hook = "The evidence points to one specific, fixable gap."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(_refs_for_node(key_insight)))


_MESSAGING_HINTS = ("message", "messaging", "promise", "clarity")


def _copy_for_contrast(winner, fingerprint: str) -> ArchetypeCopyResult:
    from app.insights.evidence_engine import effective_valence

    a, b = winner.nodes[0], winner.nodes[1] if len(winner.nodes) > 1 else winner.nodes[0]
    positive = a if effective_valence(a) >= effective_valence(b) else b
    negative = b if positive is a else a
    refs = _dedup(_refs_for_node(positive) + _refs_for_node(negative))

    if any(hint in negative.label.lower() for hint in _MESSAGING_HINTS):
        templates = [
            "Strong execution. Weak messaging.",
            f"{_sentence_case(positive.label)}. One messaging gap.",
        ]
        hook = "The page is structurally strong, but the product promise is less clear."
    else:
        templates = [
            f"{_sentence_case(positive.label)}. {_sentence_case(negative.label)}.",
        ]
        hook = "The storefront looks polished, but the trust structure tells another story."
    headline = templates[_template_index(fingerprint, len(templates))]
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=refs)


def _copy_for_anomaly(winner, fingerprint: str) -> ArchetypeCopyResult:
    refs = _refs_for_node(winner.primary)
    count_fact = next((f for f in winner.primary.evidence if isinstance(f.value, (int, float))), None)
    ads_node = next((n for n in winner.nodes if n.id != winner.primary.id), None)
    if count_fact is not None and ads_node is not None:
        headline = f"{int(count_fact.value)} products — but the ad activity tells another story."
        refs += _refs_for_node(ads_node)
    else:
        headline = f"{_sentence_case(winner.primary.label)}."
    hook = "The catalog size and the ad spend don't add up the way you'd expect."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(refs))


def _copy_for_risk(key_insight, fingerprint: str) -> ArchetypeCopyResult:
    headline = f"A risk worth watching: {key_insight.label.lower()}."
    hook = "If this pattern holds, it's worth acting on before it compounds."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(_refs_for_node(key_insight)))


def _copy_for_opportunity(key_insight, fingerprint: str) -> ArchetypeCopyResult:
    headline = f"An opportunity in the data: {key_insight.label.lower()}."
    hook = "The signal is there — it just hasn't been leaned into yet."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(_refs_for_node(key_insight)))


def _copy_for_tech_stack(key_insight, fingerprint: str) -> ArchetypeCopyResult:
    from app.insights.evidence_engine import effective_valence

    headline = f"{_sentence_case(key_insight.label)}."
    if effective_valence(key_insight) < 0:
        hook = "Under the hood, the stack is adding friction the storefront doesn't need."
    else:
        hook = "The tech stack is pulling its weight, not fighting the storefront."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(_refs_for_node(key_insight)))


def _copy_for_generic(key_insight, fingerprint: str) -> ArchetypeCopyResult:
    if key_insight is None:
        return ArchetypeCopyResult(headline=None, hook=None, copy_evidence_refs=[])
    headline = f"{_sentence_case(key_insight.label)}."
    if key_insight.semantic_type.value == "RECOMMENDATION":
        hook = "There's a specific, evidenced fix waiting here."
    else:
        hook = "The evidence points to one clear, specific story."
    return ArchetypeCopyResult(headline=headline, hook=hook, copy_evidence_refs=_dedup(_refs_for_node(key_insight)))


def _enforce_no_generic_negative_for_positive_archetypes(archetype: str, result: ArchetypeCopyResult) -> ArchetypeCopyResult:
    """Runtime safety net for spec section 33: a positive-archetype story
    must never carry the old generic negative filler language, even if a
    future template edit accidentally reintroduces it."""
    if archetype not in _POSITIVE_ARCHETYPES or not result.hook:
        return result
    lowered = result.hook.lower()
    if any(word in lowered for word in _BANNED_NEGATIVE_WORDS):
        return ArchetypeCopyResult(headline=result.headline, hook=_SAFE_POSITIVE_HOOK, copy_evidence_refs=result.copy_evidence_refs)
    return result


def generate_archetype_copy(
    *,
    archetype: str | None,
    key_insight,  # StoryCandidate | None
    winner,  # StoryCandidateGraph | None
    primary_pattern: dict | None,
    fingerprint: str,
) -> ArchetypeCopyResult:
    """
    Main entrypoint. `archetype` selects the copy family (spec section 8);
    within a family, `fingerprint` deterministically selects which template
    is used (spec section 13) so re-running the same story yields the same
    copy. Falls back to a neutral generic template for any archetype
    without its own family (e.g. RECOMMENDATION) or when there isn't enough
    on the winning candidate to build a richer sentence.
    """
    if winner is None or key_insight is None:
        return ArchetypeCopyResult(headline=None, hook=None, copy_evidence_refs=[])

    builders = {
        "PATTERN": lambda: _copy_for_pattern(winner, primary_pattern, fingerprint),
        "TRUST_GAP": lambda: _copy_for_trust_gap(winner, fingerprint),
        "CONVERSION_GAP": lambda: _copy_for_conversion_gap(winner, fingerprint),
        "PRODUCT_EXPERIENCE": lambda: _copy_for_product_experience(winner, fingerprint),
        "STRENGTH_PROOF": lambda: _copy_for_strength_proof(key_insight, fingerprint),
        "WEAKNESS_DIAGNOSIS": lambda: _copy_for_weakness_diagnosis(key_insight, fingerprint),
        "CONTRAST": lambda: _copy_for_contrast(winner, fingerprint),
        "ANOMALY": lambda: _copy_for_anomaly(winner, fingerprint),
        "RISK": lambda: _copy_for_risk(key_insight, fingerprint),
        "OPPORTUNITY": lambda: _copy_for_opportunity(key_insight, fingerprint),
        "TECH_STACK": lambda: _copy_for_tech_stack(key_insight, fingerprint),
    }
    builder = builders.get(archetype or "")
    result = builder() if builder is not None else _copy_for_generic(key_insight, fingerprint)
    return _enforce_no_generic_negative_for_positive_archetypes(archetype or "", result)
