"""
Social Story Renderer Contract (V5 spec sections 29-30).

The final, versioned JSON shape a future Interactive Intelligence Graph
Renderer will consume directly. Built ON TOP OF the already-sanitized
public dict (`app/content/publish_sanitizer.py::sanitize_for_publish`) --
it never re-reads raw ContentOutput/internal pipeline objects, so nothing
that sanitize_for_publish already stripped (contact info, debug factors,
...) can leak back in here.
"""
from __future__ import annotations

from typing import Any

from app.schemas.insight import RENDERER_CONTRACT_VERSION


def build_renderer_contract(sanitized: dict[str, Any]) -> dict[str, Any]:
    """Reshapes a sanitized ContentOutput dict into the versioned renderer
    contract (spec section 29). `sanitized` must already be the output of
    `sanitize_for_publish()` -- this function does no further redaction."""
    graph_story = sanitized["graph_story"]
    return {
        "renderer_contract_version": RENDERER_CONTRACT_VERSION,
        "store": sanitized["store"],
        "view_mode": sanitized["view_mode"],
        "story_state": sanitized["story_state"],
        "story_archetype": sanitized["story_archetype"],
        "headline": sanitized["headline"],
        "hook": sanitized["hook"],
        "graph_story": {
            "nodes": graph_story["nodes"],
            "edges": graph_story["edges"],
            "story_path": graph_story["story_path"],
            "story_beats": graph_story["story_beats"],
            "clusters": graph_story["clusters"],
            "layout_hint": graph_story["layout_hint"],
        },
        "key_insight": sanitized["key_insight"],
        "primary_pattern": sanitized["primary_pattern"],
        "secondary_patterns": sanitized["secondary_patterns"],
        "scores": {
            "social": sanitized["social_score"],
            "graph_quality": sanitized["graph_quality_score"],
            "story_candidate": sanitized["story_candidate_score"],
            "novelty": sanitized["novelty_score"],
            "story_pattern_alignment": sanitized["story_pattern_alignment_score"],
        },
        "publishability": {
            "label": sanitized["publishability"],
            **(sanitized["publishability_reason"] if isinstance(sanitized["publishability_reason"], dict) else {}),
        },
        "story_fingerprint": sanitized["story_fingerprint"],
    }
