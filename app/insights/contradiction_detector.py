"""
Contradiction detection (spec section 20).

Doctor-derived and Blueprint-derived diagnoses for the same "dimension"
(e.g. both about trust) are built as independent candidates (see
app/insights/evidence_engine.py). If two candidates on the same dimension
disagree in valence (one says STRENGTH/positive, the other WEAKNESS/
negative), that's a contradiction: different sources of Merchant
Intelligence disagree about the same store.

We never silently delete one side. `detect_and_resolve` reports every
contradiction it finds, and only for STORY CONSTRUCTION PURPOSES keeps the
higher-confidence, better-evidenced side in the working candidate pool
(spec: "Story Builder çelişkili claim'i kullanmadan önce confidence/
evidence kontrolü yapsın") — the contradiction itself is still reported.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.insights.evidence_engine import StoryCandidate, effective_valence


@dataclass
class Contradiction:
    dimension: str
    left: str  # candidate id
    right: str  # candidate id
    reason: str


def detect_and_resolve(candidates: list[StoryCandidate]) -> tuple[list[StoryCandidate], list[Contradiction]]:
    by_dimension: dict[str, list[StoryCandidate]] = {}
    for c in candidates:
        if c.dimension:
            by_dimension.setdefault(c.dimension, []).append(c)

    contradictions: list[Contradiction] = []
    dropped_ids: set[str] = set()

    for dimension, group in by_dimension.items():
        if len(group) < 2:
            continue
        for i, a in enumerate(group):
            for b in group[i + 1 :]:
                va, vb = effective_valence(a), effective_valence(b)
                if va == 0 or vb == 0 or va == vb:
                    continue
                contradictions.append(
                    Contradiction(
                        dimension=dimension,
                        left=a.id,
                        right=b.id,
                        reason=f"{a.source} says {a.label!r}, {b.source} says {b.label!r} for the same dimension ({dimension})",
                    )
                )
                # Keep the higher-confidence, better-evidenced side in the
                # working pool; the weaker side is dropped from story
                # construction but the contradiction stays reported.
                loser = a if (a.confidence, a.evidence_quality) < (b.confidence, b.evidence_quality) else b
                dropped_ids.add(loser.id)

    resolved = [c for c in candidates if c.id not in dropped_ids]
    return resolved, contradictions
