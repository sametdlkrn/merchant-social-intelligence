"""
Pilot dataset selection.

Per the initial scope: only stores with high data integrity go into the
pilot dataset, capped at 50 stores, default run size 20 (via --limit).
"""
from __future__ import annotations

from app.schemas.store import NormalizedStore

MAX_PILOT_STORES = 50
DEFAULT_PILOT_STORES = 20
MIN_COMPLETENESS_SCORE = 70.0  # heuristic threshold, tune later


def is_pilot_eligible(store: NormalizedStore) -> bool:
    if store.data_completeness_score < MIN_COMPLETENESS_SCORE:
        return False
    # StoreDoctor analysis must have produced at least some signals.
    if not store.doctor.signals:
        return False
    return True


def select_pilot_stores(stores: list[NormalizedStore], limit: int) -> list[NormalizedStore]:
    capped_limit = max(0, min(limit, MAX_PILOT_STORES))
    eligible = [s for s in stores if is_pilot_eligible(s)]
    eligible.sort(key=lambda s: s.data_completeness_score, reverse=True)
    return eligible[:capped_limit]
