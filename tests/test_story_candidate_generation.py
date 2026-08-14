"""
V4 spec section 4: the pipeline generates MULTIPLE story candidates for a
store, not just one.
"""
from __future__ import annotations

from app.graph.contrast_engine import detect_contrasts
from app.graph.story_candidates import generate_story_candidates
from app.insights.contradiction_detector import detect_and_resolve
from app.insights.evidence_engine import build_candidates
from app.scoring.pattern_discovery import discover_patterns
from app.scoring.pattern_engine import evaluate_patterns, load_pattern_definitions
from app.utils.normalization import normalize_store
from tests.fixtures.sample_bundles import blueprint_real_insight_bundle, cgawatches_com_bundle, incomplete_bundle
from tests.pipeline_helper import CONFIG_ROOT


def _candidates_for(bundle):
    store = normalize_store(bundle)
    pattern_defs = load_pattern_definitions(CONFIG_ROOT / "patterns.yaml")
    patterns = evaluate_patterns(store, pattern_defs)
    candidates = build_candidates(store, patterns)
    resolved, _ = detect_and_resolve(candidates)
    contrasts = detect_contrasts(resolved)
    discovered = discover_patterns(store)
    return generate_story_candidates(store, resolved, contrasts, discovered)


def test_multiple_candidates_generated_for_a_rich_store():
    candidates = _candidates_for(blueprint_real_insight_bundle())
    assert len(candidates) >= 3


def test_cgawatches_has_both_a_plain_and_a_pattern_candidate():
    candidates = _candidates_for(cgawatches_com_bundle())
    keys = {c.key for c in candidates}
    assert "evidence:strong_product_page" in keys
    assert "pattern:rich_product_content" in keys


def test_no_candidates_for_empty_store():
    candidates = _candidates_for(incomplete_bundle())
    assert candidates == []


def test_every_candidate_node_has_real_evidence():
    for candidate in _candidates_for(blueprint_real_insight_bundle()):
        for node in candidate.nodes:
            assert node.evidence, f"node {node.id} has no evidence"
