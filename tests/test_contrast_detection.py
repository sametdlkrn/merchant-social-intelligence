from app.graph.contrast_engine import annotate_contrast_strength, detect_contrasts
from app.insights.contradiction_detector import detect_and_resolve
from app.insights.evidence_engine import build_candidates
from app.scoring.pattern_engine import evaluate_patterns, load_pattern_definitions
from app.utils.normalization import normalize_store
from tests.fixtures.sample_bundles import blueprint_real_insight_bundle
from tests.pipeline_helper import CONFIG_ROOT


def test_contrast_only_detected_when_both_sides_have_evidence():
    store = normalize_store(blueprint_real_insight_bundle())
    pattern_defs = load_pattern_definitions(CONFIG_ROOT / "patterns.yaml")
    patterns = evaluate_patterns(store, pattern_defs)
    candidates = build_candidates(store, patterns)
    resolved, _ = detect_and_resolve(candidates)

    contrasts = detect_contrasts(resolved)
    assert contrasts
    for c in contrasts:
        assert c.score > 0
        assert c.evidence


def test_contrast_strength_annotated_onto_candidates_before_selection():
    store = normalize_store(blueprint_real_insight_bundle())
    pattern_defs = load_pattern_definitions(CONFIG_ROOT / "patterns.yaml")
    patterns = evaluate_patterns(store, pattern_defs)
    candidates = build_candidates(store, patterns)
    resolved, _ = detect_and_resolve(candidates)
    contrasts = detect_contrasts(resolved)
    annotate_contrast_strength(resolved, contrasts)

    trust = next(c for c in resolved if c.kind == "weak_trust_layer")
    assert trust.contrast_strength > 0


def test_no_contrast_invented_for_a_single_sided_store():
    from tests.fixtures.sample_bundles import bingeknitting_mx_bundle

    store = normalize_store(bingeknitting_mx_bundle())
    pattern_defs = load_pattern_definitions(CONFIG_ROOT / "patterns.yaml")
    patterns = evaluate_patterns(store, pattern_defs)
    candidates = build_candidates(store, patterns)
    resolved, _ = detect_and_resolve(candidates)
    contrasts = detect_contrasts(resolved)
    assert contrasts == []
