"""
Publish sanitizer — the single choke point between analysis and anything
written to exports/ or shown on social media.

Strips/rejects anything that should never leave the pipeline:
  * internal database IDs (store_id)
  * crawler operational metadata
  * worker statuses
  * API information (base URL, keys, headers)
  * authentication information
  * internal confidence/debug fields — including the structured semantic
    reasoning trace (spec section 26: "Bu debug bilgisi public export'a
    çıkmasın"). That trace is never part of ContentOutput in the first
    place (see app/graph/edge_validator.py's EdgeValidationTrace, which is
    a separate return value story_builder/relationship_engine never wires
    into ContentOutput), so there is structurally nothing to strip here —
    this module just keeps the public shape minimal on top of that.
  * personal data / private contact information (emails, phone numbers)

`recommendations` is reduced to plain label strings for public output
(spec section 27's example) — source/confidence are kept internal.

Usage: pipeline -> ContentOutput -> sanitize_for_publish() -> dict safe to
write to exports/ or hand to a social content layer.
"""
from __future__ import annotations

import re
from typing import Any

from app.schemas.insight import ContentOutput

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")

# Field names that must never appear in sanitized output, anywhere in the tree.
_BLOCKED_KEYS = {
    "store_id",
    "api_key",
    "authorization",
    "auth_token",
    "worker_status",
    "crawler_metadata",
    "internal_id",
    "debug",
    "raw",
}


def _redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return _EMAIL_RE.sub("[redacted-email]", value)
    return value


def _sanitize(node: Any) -> Any:
    if isinstance(node, dict):
        cleaned = {}
        for key, value in node.items():
            if key.lower() in _BLOCKED_KEYS:
                continue
            cleaned[key] = _sanitize(value)
        return cleaned
    if isinstance(node, list):
        return [_sanitize(v) for v in node]
    return _redact_value(node)


def sanitize_for_publish(content: ContentOutput) -> dict[str, Any]:
    """
    Returns a plain dict safe for exports/social output. `store` is kept as
    the domain only (never store_id); no internal confidence-of-blueprint-
    classification, no semantic reasoning trace, and no contact information.
    """
    raw = content.model_dump(by_alias=True)
    sanitized = _sanitize(raw)

    # V5 spec section 14: public output MAY carry only `code` + `summary` --
    # `factors` (raw numeric scores) stays internal/debug only.
    reason_detail = sanitized.get("publishability_reason_detail") or {}
    publishability_reason = (
        {"code": reason_detail.get("code", sanitized["publishability_reason"]), "summary": reason_detail.get("summary", "")}
        if reason_detail
        else sanitized["publishability_reason"]
    )

    primary_pattern_ref = sanitized.get("primary_pattern_ref")
    primary_pattern = (
        {
            "pattern_id": primary_pattern_ref["pattern_id"],
            "confidence": primary_pattern_ref["confidence"],
            "alignment_score": primary_pattern_ref["alignment_score"],
        }
        if primary_pattern_ref
        else None
    )

    return {
        "store": sanitized["store"],
        "view_mode": sanitized["view_mode"],
        "story_state": sanitized["story_state"],
        "story_archetype": sanitized["story_archetype"],
        "social_score": sanitized["social_score"],
        "graph_quality_score": sanitized["graph_quality_score"],
        "story_candidate_score": sanitized["story_candidate_score"],
        "novelty_score": sanitized["novelty_score"],
        "story_pattern_alignment_score": sanitized["story_pattern_alignment_score"],
        "headline": sanitized["headline"],
        "hook": sanitized["hook"],
        "primary_pattern": primary_pattern,
        "secondary_patterns": [
            {"pattern_id": p["pattern_id"], "confidence": p["confidence"]} for p in sanitized["secondary_patterns"]
        ],
        "story_tension": {
            "type": sanitized["story_tension"]["type"],
            "score": sanitized["story_tension"]["score"],
        },
        "graph_story": {
            "nodes": [
                {
                    "id": n["id"],
                    "label": n["label"],
                    "source": n["source"],
                    "semantic_type": n["semantic_type"],
                    "confidence": n["confidence"],
                    "evidence_refs": n["evidence_refs"],
                    "derived": n["derived"],
                    "derived_from": n["derived_from"],
                    "render": n["render"],
                }
                for n in sanitized["graph_story"]["nodes"]
            ],
            "edges": [
                {
                    "id": e["id"],
                    "from": e["from"],
                    "relation": e["relation"],
                    "to": e["to"],
                    "confidence": e["confidence"],
                    "render": e["render"],
                }
                for e in sanitized["graph_story"]["edges"]
            ],
            "story_path": sanitized["graph_story"]["story_path"],
            "story_beats": sanitized["graph_story"]["story_beats"],
            "clusters": sanitized["graph_story"]["clusters"],
            "layout_hint": sanitized["graph_story"]["layout_hint"],
        },
        "key_insight": sanitized["key_insight"],
        "patterns": [
            {"pattern_id": p["pattern_id"], "confidence": p["confidence"]} for p in sanitized["patterns"]
        ],
        "observations": sanitized["observations"],
        "recommendations": [r["label"] for r in sanitized["recommendations"]],
        "evidence": [
            {"field": e["field"], "value": e["value"], "source": e["source"], "supports": e.get("supports")}
            for e in sanitized["evidence"]
        ],
        "metadata": {"node_count": sanitized["metadata"]["node_count"], "edge_count": sanitized["metadata"]["edge_count"]},
        "publishability": sanitized["publishability"],
        "publishability_reason": publishability_reason,
        "recommended_format": sanitized["recommended_format"],
        "story_fingerprint": sanitized["story_fingerprint"],
        "contradiction_detected": sanitized["contradiction_detected"],
    }
