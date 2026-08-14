"""
Rule-based pattern detection engine.

Patterns are declared in app/config/patterns.yaml (not hard-coded), each
with a small list of field-path conditions. This module evaluates those
conditions against a NormalizedStore and returns PatternMatch objects with
evidence strings suitable for downstream insights/content.

No machine learning here by design (see project scope, Phase 3).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.schemas.insight import PatternMatch
from app.schemas.store import NormalizedStore

_OPS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gte": lambda a, b: a is not None and a >= b,
    "lte": lambda a, b: a is not None and a <= b,
    "gt": lambda a, b: a is not None and a > b,
    "lt": lambda a, b: a is not None and a < b,
}


def load_pattern_definitions(path: Path) -> list[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("patterns", [])


def _resolve_field(store: NormalizedStore, field_path: str) -> Any:
    """
    Mini field-path resolver.

    Supports:
      radar.<attr>                 -> store.radar.<attr>
      radar.apps_count             -> len(store.radar.apps)
      radar.social_platforms_count -> len(store.radar.social_platforms)
      doctor.signal.<name>         -> store.doctor.get(<name>).present
    """
    parts = field_path.split(".")

    if parts[0] == "radar":
        if parts[1] == "apps_count":
            return len(store.radar.apps)
        if parts[1] == "social_platforms_count":
            return len(store.radar.social_platforms)
        return getattr(store.radar, parts[1], None)

    if parts[0] == "doctor" and parts[1] == "signal":
        signal = store.doctor.get(parts[2])
        return signal.present if signal else None

    return None


def _evaluate_condition(store: NormalizedStore, condition: dict[str, Any]) -> tuple[bool, str]:
    field = condition["field"]
    op = condition["op"]
    expected = condition["value"]
    actual = _resolve_field(store, field)

    op_fn = _OPS.get(op)
    if op_fn is None:
        raise ValueError(f"Unknown pattern operator: {op}")

    matched = op_fn(actual, expected)
    evidence = f"{field}={actual!r} ({op} {expected!r})"
    return matched, evidence


def evaluate_patterns(store: NormalizedStore, pattern_defs: list[dict[str, Any]]) -> list[PatternMatch]:
    matches: list[PatternMatch] = []

    for pattern_def in pattern_defs:
        evidence: list[str] = []
        all_matched = True
        for condition in pattern_def.get("conditions", []):
            matched, ev = _evaluate_condition(store, condition)
            evidence.append(ev)
            if not matched:
                all_matched = False

        if all_matched and pattern_def.get("conditions"):
            matches.append(
                PatternMatch(
                    id=pattern_def["id"],
                    title=pattern_def["title"],
                    description=pattern_def["description"].strip(),
                    evidence=evidence,
                    confidence=pattern_def.get("confidence", 0.5),
                    social_relevance=pattern_def.get("social_relevance", 0.5),
                )
            )

    return matches
