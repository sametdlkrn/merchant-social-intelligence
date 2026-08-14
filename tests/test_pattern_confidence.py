"""
V4 spec section 14: every discovered pattern must be shaped like
{"pattern_id": "", "confidence": 0, "supporting_evidence": [], "semantic_clusters": []}
-- never a bare boolean.
"""
from __future__ import annotations

from app.scoring.pattern_discovery import discover_patterns
from app.utils.normalization import normalize_store
from tests.fixtures.sample_bundles import cgawatches_com_bundle


def test_pattern_confidence_is_bounded_0_1():
    store = normalize_store(cgawatches_com_bundle())
    for pattern in discover_patterns(store):
        assert 0.0 <= pattern.confidence <= 1.0


def test_pattern_shape_has_all_required_fields():
    store = normalize_store(cgawatches_com_bundle())
    discovered = discover_patterns(store)
    assert discovered
    for pattern in discovered:
        assert hasattr(pattern, "pattern_id")
        assert hasattr(pattern, "confidence")
        assert hasattr(pattern, "supporting_evidence")
        assert hasattr(pattern, "semantic_clusters")
        assert isinstance(pattern.supporting_evidence, list)
        assert isinstance(pattern.semantic_clusters, list)


def test_pattern_confidence_is_never_a_bare_bool():
    store = normalize_store(cgawatches_com_bundle())
    for pattern in discover_patterns(store):
        assert not isinstance(pattern.confidence, bool)
        assert isinstance(pattern.confidence, float)


def test_pattern_appears_in_content_output_with_confidence():
    from tests.pipeline_helper import run_pipeline

    result = run_pipeline(cgawatches_com_bundle())
    for p in result.content.patterns:
        assert p.confidence is not None
        assert p.pattern_id
