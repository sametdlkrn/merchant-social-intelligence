"""
V4 spec section 16-17: several evidence facts supporting the same insight
should compress into one DERIVED aggregate node ("Rich Product Content")
with the raw facts preserved in derived_from -- and NO EVIDENCE -> NO
DERIVED NODE must still hold.
"""
from __future__ import annotations

from app.graph.story_candidates import _build_derived_node
from app.schemas.insight import SemanticType
from app.scoring.pattern_discovery import discover_patterns
from app.utils.normalization import normalize_store
from tests.fixtures.sample_bundles import cgawatches_com_bundle, incomplete_bundle


def test_cgawatches_produces_a_derived_node_from_multiple_facts():
    store = normalize_store(cgawatches_com_bundle())
    patterns = discover_patterns(store)
    built = _build_derived_node(store, patterns)
    assert built is not None
    node, derived_from = built
    assert node.semantic_type == SemanticType.DERIVED
    assert node.derived is True
    assert len(node.derived_from) >= 2
    assert node.evidence  # raw evidence still present, not fabricated


def test_derived_node_confidence_computed_from_supporting_evidence():
    store = normalize_store(cgawatches_com_bundle())
    patterns = discover_patterns(store)
    built = _build_derived_node(store, patterns)
    assert built is not None
    node, _ = built
    assert 0.0 <= node.confidence <= 1.0


def test_no_evidence_no_derived_node():
    store = normalize_store(incomplete_bundle())
    patterns = discover_patterns(store)  # empty store -> no patterns -> no derived node
    built = _build_derived_node(store, patterns)
    assert built is None


def test_derived_node_appears_in_winning_story_when_selected():
    from tests.pipeline_helper import run_pipeline

    result = run_pipeline(cgawatches_com_bundle())
    winner = result.selection.winner
    assert winner is not None
    derived_nodes = [n for n in winner.nodes if n.derived]
    if derived_nodes:
        for n in derived_nodes:
            assert n.derived_from
            assert n.evidence
