"""
Story Selector (V4) — ties together candidate generation
(app/graph/story_candidates.py), scoring (app/scoring/story_candidate_score.py),
novelty (app/graph/novelty_engine.py), and the duplicate/diversity
penalties into ONE call: "of everything we could tell about this store,
which is the single best, most differentiated, most publishable story?"

This is the new top of the Graph Story pipeline for V4. main.py and
scripts/sample_run.py call `select_best_story` once per store.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.content.content_generator import generate_story_fingerprint_v2
from app.graph.novelty_engine import archetype_diversity_penalty, duplicate_story_penalty, load_history
from app.graph.story_candidates import StoryCandidateGraph, generate_story_candidates
from app.insights.evidence_engine import StoryCandidate
from app.schemas.insight import Contrast, DiscoveredPattern
from app.schemas.store import NormalizedStore
from app.scoring.story_candidate_score import StoryCandidateScoreConfig, score_story_candidate


@dataclass
class DebugTraceEntry:
    candidate: str
    candidate_score: float
    evidence_strength: float
    novelty: float
    duplicate_penalty: int
    final_score: float
    status: str  # "SELECTED" | "REJECTED"


@dataclass
class StorySelectionResult:
    winner: StoryCandidateGraph | None
    story_candidate_score: float
    novelty_score: float
    fingerprint: str
    debug_trace: list[DebugTraceEntry] = field(default_factory=list)


def select_best_story(
    store: NormalizedStore,
    resolved: list[StoryCandidate],
    contrasts: list[Contrast],
    discovered_patterns: list[DiscoveredPattern],
    history_path,
    config: StoryCandidateScoreConfig,
) -> StorySelectionResult:
    candidates = generate_story_candidates(store, resolved, contrasts, discovered_patterns)
    if not candidates:
        return StorySelectionResult(winner=None, story_candidate_score=0.0, novelty_score=0.0, fingerprint="")

    history = load_history(history_path)
    all_keys = [c.key for c in candidates]

    scored: list[tuple[StoryCandidateGraph, float, float, dict, str, int]] = []
    for candidate in candidates:
        fingerprint = generate_story_fingerprint_v2(candidate)
        other_keys = [k for k in all_keys if k != candidate.key]
        base_score, components = score_story_candidate(
            candidate,
            store=store.domain,
            fingerprint=fingerprint,
            other_candidate_keys=other_keys,
            history=history,
            config=config,
        )
        dup_penalty = duplicate_story_penalty(fingerprint, history, config.duplicate_penalty)
        div_penalty = archetype_diversity_penalty(candidate.archetype, history, config.diversity)
        final_score = max(0.0, min(100.0, base_score + dup_penalty + div_penalty))
        scored.append((candidate, base_score, final_score, components, fingerprint, dup_penalty))

    scored.sort(key=lambda t: t[2], reverse=True)
    winner, winner_base, winner_final, winner_components, winner_fingerprint, winner_dup = scored[0]

    debug_trace = [
        DebugTraceEntry(
            candidate=c.primary.label,
            candidate_score=base,
            evidence_strength=components["evidence_strength"],
            novelty=components["novelty"],
            duplicate_penalty=dup,
            final_score=final,
            status="SELECTED" if c is winner else "REJECTED",
        )
        for c, base, final, components, fp, dup in scored
    ]

    return StorySelectionResult(
        winner=winner,
        story_candidate_score=winner_final,
        novelty_score=winner_components["novelty"],
        fingerprint=winner_fingerprint,
        debug_trace=debug_trace,
    )
