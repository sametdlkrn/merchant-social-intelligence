"""
V4 spec section 5/15: candidates are scored with
app/scoring/story_candidate_score.py and the best one wins -- a
pattern/multi-evidence candidate should be able to outrank a plain
single-signal candidate when it has stronger evidence and pattern support.
"""
from __future__ import annotations

from app.scoring.story_candidate_score import load_story_candidate_score_config, score_story_candidate
from tests.fixtures.sample_bundles import cgawatches_com_bundle
from tests.pipeline_helper import CONFIG_ROOT, TEST_HISTORY_PATH, run_pipeline


def test_score_is_bounded_0_100_for_every_candidate():
    from app.graph.contrast_engine import detect_contrasts
    from app.graph.story_candidates import generate_story_candidates
    from app.insights.contradiction_detector import detect_and_resolve
    from app.insights.evidence_engine import build_candidates
    from app.scoring.pattern_discovery import discover_patterns
    from app.scoring.pattern_engine import evaluate_patterns, load_pattern_definitions
    from app.utils.normalization import normalize_store

    store = normalize_store(cgawatches_com_bundle())
    pattern_defs = load_pattern_definitions(CONFIG_ROOT / "patterns.yaml")
    patterns = evaluate_patterns(store, pattern_defs)
    candidates = build_candidates(store, patterns)
    resolved, _ = detect_and_resolve(candidates)
    contrasts = detect_contrasts(resolved)
    discovered = discover_patterns(store)
    graphs = generate_story_candidates(store, resolved, contrasts, discovered)
    config = load_story_candidate_score_config(CONFIG_ROOT / "story_candidate_score.yaml")

    for graph in graphs:
        score, components = score_story_candidate(
            graph,
            store=store.domain,
            fingerprint="dummy",
            other_candidate_keys=[c.key for c in graphs if c.key != graph.key],
            history=[],
            config=config,
        )
        assert 0 <= score <= 100
        assert set(components.keys()) == set(config.weights.keys())


def test_pattern_candidate_selected_over_plain_strength_when_stronger():
    result = run_pipeline(cgawatches_com_bundle())
    winner = result.selection.winner
    assert winner is not None
    # The pattern-derived "Rich Product Content" story is stronger evidence
    # than a bare single-fact strength claim; the selector should have
    # picked the pattern-backed candidate.
    assert winner.discovered_pattern is not None or winner.primary.derived


def test_debug_trace_includes_every_candidate_with_one_selected():
    result = run_pipeline(cgawatches_com_bundle())
    trace = result.selection.debug_trace
    assert len(trace) >= 1
    selected = [t for t in trace if t.status == "SELECTED"]
    assert len(selected) == 1
