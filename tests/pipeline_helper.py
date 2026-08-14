"""
Shared V4 pipeline runner for tests — mirrors main.py's process_store /
scripts/sample_run.py exactly, so every test exercises the real wiring
instead of a hand-rolled subset of it.

V4 pipeline order (spec section 37):
  RAW -> NORMALIZED -> SEMANTIC CLASSIFICATION -> EVIDENCE LINKING
  -> VALID EDGE GENERATION -> CONTRAST DETECTION -> PATTERN DISCOVERY
  -> STORY CANDIDATE GENERATION -> NOVELTY / DUPLICATE / DIVERSITY SCORING
  -> BEST STORY SELECTION -> STORY STATE -> GRAPH QUALITY -> SOCIAL SCORING
  -> PUBLISHABILITY V2 -> CONTENT GENERATION -> SANITIZE
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.content.content_generator import generate_content
from app.content.publish_sanitizer import sanitize_for_publish
from app.graph.novelty_engine import load_history
from app.graph.story_selector import StorySelectionResult, select_best_story
from app.graph.story_state import compute_story_state
from app.graph.story_tension import compute_story_tension
from app.insights.contradiction_detector import detect_and_resolve
from app.insights.evidence_engine import build_candidates
from app.schemas.insight import StoryState
from app.scoring.graph_quality import compute_graph_quality_score
from app.scoring.pattern_discovery import discover_patterns
from app.scoring.pattern_engine import evaluate_patterns, load_pattern_definitions
from app.scoring.publishability import (
    classify_publishability_v2,
    describe_publishability_reason,
    load_publishability_bands,
    load_publishability_v2_thresholds,
)
from app.scoring.social_score import compute_social_score, load_social_score_weights
from app.scoring.story_candidate_score import load_story_candidate_score_config
from app.utils.normalization import normalize_store

CONFIG_ROOT = Path(__file__).resolve().parents[1] / "app" / "config"
# A dedicated, throwaway history file for tests -- never touches the real
# app/../data/story_history.json used by main.py / scripts/sample_run.py.
TEST_HISTORY_PATH = Path(__file__).resolve().parent / "fixtures" / "_test_story_history.json"


@dataclass
class PipelineResult:
    store: object
    patterns: list
    candidates: list
    resolved: list
    contradictions: list
    contrasts: list
    discovered_patterns: list
    selection: StorySelectionResult
    story_state: StoryState
    graph_quality_score: float
    social_score: float
    publishability: str
    publishability_reason: str
    content: object
    sanitized: dict

    @property
    def key_insight(self):
        return self.selection.winner.primary if self.selection.winner else None

    @property
    def graph_result(self):
        # Backward-compat shim for older tests that referenced
        # `.graph_result.nodes/.edges/.edge_trace` (V3's GraphStoryResult
        # shape) -- the V4 winning StoryCandidateGraph exposes the same
        # attributes under `.nodes` / `.edges` / `.trace`.
        return self.selection.winner

    @property
    def tension(self):
        return self._tension


def run_pipeline(bundle, history_path: Path | None = None) -> PipelineResult:
    weights = load_social_score_weights(CONFIG_ROOT / "social_score.yaml")
    bands = load_publishability_bands(CONFIG_ROOT / "publishability.yaml")
    v2_thresholds = load_publishability_v2_thresholds(CONFIG_ROOT / "publishability.yaml")
    pattern_defs = load_pattern_definitions(CONFIG_ROOT / "patterns.yaml")
    candidate_score_config = load_story_candidate_score_config(CONFIG_ROOT / "story_candidate_score.yaml")
    history_path = history_path or TEST_HISTORY_PATH

    store = normalize_store(bundle)
    patterns = evaluate_patterns(store, pattern_defs)
    candidates = build_candidates(store, patterns)
    resolved, contradictions = detect_and_resolve(candidates)

    discovered_patterns = discover_patterns(store)

    from app.graph.contrast_engine import detect_contrasts

    contrasts = detect_contrasts(resolved)

    selection = select_best_story(store, resolved, contrasts, discovered_patterns, history_path, candidate_score_config)
    winner = selection.winner

    nodes = winner.nodes if winner else []
    edges = winner.edges if winner else []
    trace = winner.trace if winner else []

    # V4 (spec sections 24-26): product_count/category are excluded from
    # the winning candidate's graph nodes unless they're genuinely
    # meaningful, so the *graph* node list alone can no longer answer "does
    # this store have any real signal at all" (a store can have zero graph
    # nodes but plenty of plain observations). story_state's
    # NO_DATA/INSUFFICIENT_DATA/OBSERVATION_ONLY tiers are computed from the
    # FULL resolved candidate pool; DIAGNOSIS_FOUND/RELATIONSHIP_FOUND/
    # STORY_FOUND still reflect the actual selected story's edges.
    story_state = compute_story_state(resolved, edges)
    tension = compute_story_tension([c for c in contrasts] if winner is None else ([winner.contrast] if winner.contrast else []))
    graph_quality_score = compute_graph_quality_score(nodes, edges, trace, contradictions)

    evidence_strength = (
        round(sum(n.evidence_quality for n in nodes) / len(nodes) * 100, 2) if nodes else 0.0
    )
    unsupported_claims = sum(1 for n in nodes if not n.evidence)

    social_score = compute_social_score(
        store, patterns, nodes, winner.primary if winner else None, tension, contrasts, trace, weights
    )

    has_pattern_or_contrast = winner is not None and (winner.contrast is not None or winner.discovered_pattern is not None)

    publishability, publishability_reason = classify_publishability_v2(
        story_state_value=story_state.value,
        social_score=social_score,
        graph_quality_score=graph_quality_score,
        evidence_strength=evidence_strength,
        story_candidate_score=selection.story_candidate_score,
        novelty_score=selection.novelty_score,
        unsupported_claims=unsupported_claims,
        contradiction_detected=bool(contradictions),
        bands=bands,
        thresholds=v2_thresholds,
        has_pattern_or_contrast=has_pattern_or_contrast,
    )
    publishability_reason_detail = describe_publishability_reason(
        publishability_reason,
        {
            "story_candidate_score": selection.story_candidate_score,
            "graph_quality_score": graph_quality_score,
            "novelty_score": selection.novelty_score,
            "social_score": social_score,
        },
    )

    content = generate_content(
        store,
        patterns,
        resolved,
        winner,
        story_state,
        tension,
        social_score,
        graph_quality_score,
        selection.story_candidate_score,
        selection.novelty_score,
        discovered_patterns,
        publishability,
        publishability_reason,
        contradiction_detected=bool(contradictions),
        publishability_reason_detail=publishability_reason_detail,
    )
    sanitized = sanitize_for_publish(content)

    result = PipelineResult(
        store=store,
        patterns=patterns,
        candidates=candidates,
        resolved=resolved,
        contradictions=contradictions,
        contrasts=contrasts,
        discovered_patterns=discovered_patterns,
        selection=selection,
        story_state=story_state,
        graph_quality_score=graph_quality_score,
        social_score=social_score,
        publishability=publishability,
        publishability_reason=publishability_reason,
        content=content,
        sanitized=sanitized,
    )
    result._tension = tension
    return result
