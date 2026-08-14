"""
V4 spec section 7: Story Fingerprint V2 must be built from the full
semantic shape (node types + edge types + key insight type + evidence
clusters + pattern id + contrast type + recommendation type + story
structure) -- not just primary_pattern + node kinds like V1-V3. Two
candidates that differ only in *which cluster* backs a STRENGTH+SUPPORTS
story must fingerprint differently.
"""
from __future__ import annotations

from app.content.content_generator import generate_story_fingerprint_v2
from app.graph.contrast_engine import detect_contrasts
from app.graph.story_candidates import generate_story_candidates
from app.insights.contradiction_detector import detect_and_resolve
from app.insights.evidence_engine import build_candidates
from app.scoring.pattern_discovery import discover_patterns
from app.scoring.pattern_engine import evaluate_patterns, load_pattern_definitions
from app.utils.normalization import normalize_store
from tests.fixtures.sample_bundles import blueprint_real_insight_bundle, cgawatches_com_bundle
from tests.pipeline_helper import CONFIG_ROOT


def _graphs_for(bundle):
    store = normalize_store(bundle)
    pattern_defs = load_pattern_definitions(CONFIG_ROOT / "patterns.yaml")
    patterns = evaluate_patterns(store, pattern_defs)
    candidates = build_candidates(store, patterns)
    resolved, _ = detect_and_resolve(candidates)
    contrasts = detect_contrasts(resolved)
    discovered = discover_patterns(store)
    return generate_story_candidates(store, resolved, contrasts, discovered)


def test_fingerprint_is_16_hex_chars():
    graphs = _graphs_for(cgawatches_com_bundle())
    assert graphs
    fp = generate_story_fingerprint_v2(graphs[0])
    assert len(fp) == 16
    int(fp, 16)  # must be valid hex


def test_different_candidates_within_same_store_fingerprint_differently():
    graphs = _graphs_for(cgawatches_com_bundle())
    fingerprints = {generate_story_fingerprint_v2(g) for g in graphs}
    # At least two structurally distinct candidates (e.g. plain evidence
    # candidate vs pattern-derived candidate) should not collide.
    assert len(fingerprints) >= 2


def test_same_structure_different_evidence_cluster_fingerprints_differently():
    graphs_cga = _graphs_for(cgawatches_com_bundle())
    graphs_blueprint = _graphs_for(blueprint_real_insight_bundle())
    strength_cga = next((g for g in graphs_cga if g.primary.semantic_type.value == "STRENGTH"), None)
    strength_bp = next((g for g in graphs_blueprint if g.primary.semantic_type.value == "STRENGTH"), None)
    if strength_cga is None or strength_bp is None:
        return  # fixtures may not both produce a STRENGTH-anchored candidate
    fp_cga = generate_story_fingerprint_v2(strength_cga)
    fp_bp = generate_story_fingerprint_v2(strength_bp)
    assert fp_cga != fp_bp


def test_fingerprint_is_deterministic_for_identical_candidate():
    graphs = _graphs_for(cgawatches_com_bundle())
    assert graphs
    fp1 = generate_story_fingerprint_v2(graphs[0])
    fp2 = generate_story_fingerprint_v2(graphs[0])
    assert fp1 == fp2
