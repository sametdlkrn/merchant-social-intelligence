"""
Label Grammar Polish (V5 spec section 37).

Small, deterministic, hard-coded-rule pluralizer for the last word of a
human-readable label. No ML, no dictionary lookups against an external
service -- just the common English pluralization rules needed to stop
`app/insights/evidence_engine.py::humanize_field` from emitting things like
"No Refund Policys" / "No Shipping Policys" (it was blindly appending "s").

Deliberately narrow in scope: this is a label-polish utility, not a general
NLP pluralizer. It only needs to handle the vocabulary that actually shows
up in StoreDoctor/StoreRadar field names (policy, faq, gallery image,
benefit, review, ...).
"""
from __future__ import annotations

_VOWELS = set("aeiouAEIOU")

# A few irregular / awkward cases the simple suffix rules below get wrong.
_IRREGULAR_PLURALS = {
    "faq": "FAQs",
}


def pluralize_word(word: str) -> str:
    """Pluralizes a single word using common English suffix rules."""
    if not word:
        return word
    lower = word.lower()
    if lower in _IRREGULAR_PLURALS:
        return _IRREGULAR_PLURALS[lower]
    if lower.endswith("y") and len(word) > 1 and word[-2] not in _VOWELS:
        return word[:-1] + "ies"
    if lower.endswith(("s", "x", "z", "ch", "sh")):
        return word + "es"
    return word + "s"


def pluralize_phrase(phrase: str) -> str:
    """Pluralizes only the LAST word of a multi-word label, e.g.
    "Refund Policy" -> "Refund Policies", "Gallery Image" -> "Gallery Images"."""
    if not phrase:
        return phrase
    parts = phrase.split(" ")
    parts[-1] = pluralize_word(parts[-1])
    return " ".join(parts)
