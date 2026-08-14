"""
Blueprint semantic classifier (spec section 2).

Blueprint's real diagnostic/recommendation text used to be tagged as a
single blanket DIAGNOSED candidate — that's how "Clarify product promise"
(a RECOMMENDATION) ended up wired as if it were a diagnosis. This module
classifies the raw Blueprint text into one semantic bucket BEFORE it ever
becomes a candidate.

Deterministic/rule-based, no LLM (per spec). Uses keyword + shallow
grammatical signals (imperative verb at the start of the sentence is a
strong recommendation signal). Returns UNKNOWN with low confidence when no
rule confidently applies — callers must treat UNKNOWN candidates
conservatively (excluded from key_insight eligibility, see
app/schemas/insight.py::KEY_INSIGHT_ELIGIBLE_TYPES).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from app.schemas.insight import SemanticType

# Imperative verbs that, at the start of a sentence, strongly signal a
# recommendation/action item rather than a statement of fact.
_IMPERATIVE_VERBS = {
    "add", "clarify", "improve", "increase", "reduce", "optimize", "consider",
    "enable", "highlight", "showcase", "update", "revise", "strengthen",
    "fix", "remove", "simplify", "streamline", "introduce", "test", "review",
    "shorten", "expand", "rewrite", "adjust", "tighten", "boost", "enhance",
}

_RISK_KEYWORDS = ("risk", "friction", "drop-off", "dropoff", "abandon", "churn")
_PATTERN_KEYWORDS = ("pattern", "winner", "trending", "trend")
_OPPORTUNITY_KEYWORDS = ("opportunity", "potential", "could increase", "untapped")

# Blueprint's classifier only emits DIAGNOSIS/RECOMMENDATION/RISK/
# OPPORTUNITY/PATTERN/UNKNOWN (spec section 2) — STRENGTH/WEAKNESS are
# StoreDoctor-only semantic types (section 3). A Blueprint statement like
# "Weak trust layer" or "Strong trust structure" is still a DIAGNOSIS; its
# valence (positive/negative) is a separate, lower-stakes signal that
# app/insights/evidence_engine.py derives from the label text when needed
# (see evidence_engine.valence), not from the semantic_type itself.
_VALENCE_KEYWORDS = ("weak", "low", "poor", "missing", "lacking", "gap", "strong", "high", "solid", "excellent", "robust")


@dataclass(frozen=True)
class BlueprintClassification:
    semantic_type: SemanticType
    confidence: float
    reason: str


_UNKNOWN_THRESHOLD = 0.55


def _starts_with_imperative(lowered: str) -> bool:
    first_word = re.split(r"\s+", lowered.strip())[0] if lowered.strip() else ""
    first_word = re.sub(r"[^a-z]", "", first_word)
    return first_word in _IMPERATIVE_VERBS


def classify_blueprint_text(text: str) -> BlueprintClassification:
    """
    Classifies a single Blueprint diagnostic/recommendation string.
    Order of checks matters: an imperative-verb opener is checked first
    because "Improve mobile CTA visibility" would otherwise also match the
    generic "weak/strong" keyword heuristics used for diagnoses.
    """
    if not text or not text.strip():
        return BlueprintClassification(SemanticType.UNKNOWN, 0.0, "empty text")

    lowered = text.strip().lower()

    if _starts_with_imperative(lowered):
        return BlueprintClassification(
            SemanticType.RECOMMENDATION, 0.94, f"imperative verb opener: {lowered.split()[0]!r}"
        )

    if any(kw in lowered for kw in _RISK_KEYWORDS):
        return BlueprintClassification(SemanticType.RISK, 0.85, "risk/friction keyword")

    if any(kw in lowered for kw in _PATTERN_KEYWORDS):
        return BlueprintClassification(SemanticType.PATTERN, 0.8, "pattern/trend keyword")

    if any(kw in lowered for kw in _OPPORTUNITY_KEYWORDS):
        return BlueprintClassification(SemanticType.OPPORTUNITY, 0.75, "opportunity keyword")

    if any(kw in lowered for kw in _VALENCE_KEYWORDS):
        return BlueprintClassification(SemanticType.DIAGNOSIS, 0.88, "declarative strength/weakness statement")

    # A statement of fact about the store (no imperative, no clear
    # strength/weakness/risk keyword) — treat as a generic diagnosis, but
    # with only moderate confidence since we don't have a strong signal.
    if len(lowered.split()) >= 2:
        return BlueprintClassification(SemanticType.DIAGNOSIS, 0.6, "declarative statement, no strong keyword")

    return BlueprintClassification(SemanticType.UNKNOWN, 0.4, "no rule matched confidently")


def classify(text: str) -> BlueprintClassification:
    """Public entry point; downgrades low-confidence results to UNKNOWN."""
    result = classify_blueprint_text(text)
    if result.confidence < _UNKNOWN_THRESHOLD and result.semantic_type != SemanticType.UNKNOWN:
        return BlueprintClassification(SemanticType.UNKNOWN, result.confidence, result.reason)
    return result
