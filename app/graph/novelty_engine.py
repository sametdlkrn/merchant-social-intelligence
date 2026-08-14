"""
Novelty Engine (V4 spec section 6).

Reduces the odds that different stores keep surfacing the exact same
graph shape. Two levels:

  * intra_store_novelty -- among the story candidates generated for ONE
    store in this run, how different is this candidate from the others
    (a store whose top 3 candidates are all "Strong Product Page" flavored
    shouldn't get full novelty credit for any of them).
  * cross_store_novelty -- how often has this candidate's fingerprint /
    archetype shown up across PAST runs, via a lightweight local JSON
    history file (never a new database, per spec).

`record_story` is the only thing that mutates the history file, and it is
called once per run per store, only for the story that actually got
published (never for rejected candidates) -- see main.py / scripts/sample_run.py.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_history(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    return data if isinstance(data, list) else []


_MAX_HISTORY_ENTRIES = 500


def record_story(path: Path, *, store: str, fingerprint: str, archetype: str | None) -> None:
    history = load_history(path)
    history.append({"store": store, "fingerprint": fingerprint, "archetype": archetype})
    history = history[-_MAX_HISTORY_ENTRIES:]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(history, indent=2), encoding="utf-8")


def cross_store_novelty(fingerprint: str, archetype: str | None, history: list[dict[str, Any]]) -> float:
    """
    0-100. Starts at 100 and is discounted per prior occurrence of the same
    fingerprint (heavy) or the same archetype (light) in history, from
    OTHER stores (a store re-publishing its own prior story is a duplicate-
    story concern, handled separately by duplicate_story_penalty).
    """
    if not history:
        return 100.0

    exact_hits = sum(1 for h in history if h.get("fingerprint") == fingerprint)
    archetype_hits = sum(1 for h in history if archetype and h.get("archetype") == archetype)

    score = 100.0
    score -= min(exact_hits * 35.0, 70.0)
    score -= min(archetype_hits * 3.0, 30.0)
    return max(0.0, round(score, 2))


def intra_store_novelty(candidate_key: str, other_keys: list[str]) -> float:
    """
    0-100. Simple, deterministic: a candidate sharing its dimension/kind
    prefix with many of the other candidates generated for the same store
    this run is less novel *within this run* (they're all telling nearly
    the same claim from different angles).
    """
    if not other_keys:
        return 100.0
    prefix = candidate_key.split(":")[0]
    similar = sum(1 for k in other_keys if k.split(":")[0] == prefix)
    return max(0.0, round(100.0 - similar * 15.0, 2))


def duplicate_story_penalty(fingerprint: str, history: list[dict[str, Any]], config: dict[str, int]) -> int:
    """
    Spec section 8: penalty applied to the FINAL story_candidate_score of
    the winning candidate, based on how many times this exact fingerprint
    (or a close relative -- approximated here by fingerprint prefix, since
    the V2 fingerprint is itself already structure-aware, see
    app/content/content_generator.py::generate_story_fingerprint) has been
    published before.
    """
    if not history:
        return 0
    exact = sum(1 for h in history if h.get("fingerprint") == fingerprint)
    if exact >= 1:
        return -abs(config.get("exact_duplicate", 30))
    near = sum(1 for h in history if h.get("fingerprint", "")[:8] == fingerprint[:8])
    if near >= 2:
        return -abs(config.get("high_similarity", 20))
    if near >= 1:
        return -abs(config.get("moderate_similarity", 10))
    return 0


def archetype_diversity_penalty(archetype: str | None, history: list[dict[str, Any]], config: dict[str, int]) -> int:
    """Spec section 10: penalize an archetype that's dominated the recent
    publishable feed, so the same story SHAPE doesn't keep winning."""
    if not archetype:
        return 0
    lookback = config.get("lookback", 10)
    threshold = config.get("overrepresented_threshold", 4)
    recent = [h for h in history if h.get("archetype")][-lookback:]
    if not recent:
        return 0
    count = sum(1 for h in recent if h.get("archetype") == archetype)
    if count >= threshold:
        return -abs(config.get("penalty", 15))
    return 0
