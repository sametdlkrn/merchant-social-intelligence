"""
Evidence-to-insight linking (spec section 7): concrete evidence facts get
promoted into OBSERVED sub-nodes and SUPPORTS the diagnosis/strength/
weakness they back — e.g. "No Gallery Images -> SUPPORTS -> Weak Product
Page" (acmebabyco.com) and "8 Gallery Images -> SUPPORTS -> Strong Product
Page" (cgawatches.com).
"""
from __future__ import annotations

from app.schemas.insight import RelationType, SemanticType
from tests.fixtures.sample_bundles import acmebabyco_com_bundle, cgawatches_com_bundle
from tests.pipeline_helper import run_pipeline


def test_acmebabyco_has_a_supports_edge_into_weak_product_page():
    result = run_pipeline(acmebabyco_com_bundle())
    supports = [e for e in result.graph_result.edges if e.relation == RelationType.SUPPORTS and e.to == "weak_product_page"]
    assert supports
    promoted_ids = {e.from_ for e in supports}
    promoted_nodes = [n for n in result.graph_result.nodes if n.id in promoted_ids]
    assert all(n.semantic_type == SemanticType.OBSERVED for n in promoted_nodes)
    assert any("gallery" in n.label.lower() for n in promoted_nodes)


def test_cgawatches_strong_product_page_is_backed_by_real_evidence():
    """
    V4: with 4 real product-media signals present (gallery, gif, FAQ,
    benefits), pattern discovery finds MEDIA_RICH_PRODUCT_PAGE and the
    story candidate selector prefers the compressed "Rich Product Content"
    -> SUPPORTS -> "Strong Product Page" story (spec section 27's
    Candidate 3) over a single raw-evidence support edge -- a multi-
    evidence pattern outranking a single-signal story is exactly what V4
    is supposed to do (spec success criterion #5). Either way,
    "Strong Product Page" must end up genuinely evidenced, not asserted
    bare.
    """
    result = run_pipeline(cgawatches_com_bundle())
    supports = [e for e in result.graph_result.edges if e.relation == RelationType.SUPPORTS and e.to == "strong_product_page"]
    assert supports
    promoted_ids = {e.from_ for e in supports}
    promoted_nodes = [n for n in result.graph_result.nodes if n.id in promoted_ids]
    assert promoted_nodes
    labels = " ".join(n.label.lower() for n in promoted_nodes)
    derived_from = " ".join(f for n in promoted_nodes for f in n.derived_from)
    haystack = labels + " " + derived_from
    assert any(kw in haystack for kw in ("gallery", "gif", "faq", "benefit"))


def test_evidence_promotion_never_exceeds_two_direct_support_edges_per_parent():
    """The plain (non-derived) evidence-support candidate never promotes
    more than 2 raw facts directly -- app/graph/story_candidates.py's
    `_promote_evidence_nodes(primary, max_n=2)`."""
    from app.graph.story_candidates import generate_story_candidates
    from app.insights.contradiction_detector import detect_and_resolve
    from app.insights.evidence_engine import build_candidates
    from app.scoring.pattern_discovery import discover_patterns
    from app.utils.normalization import normalize_store
    from tests.pipeline_helper import CONFIG_ROOT
    from app.scoring.pattern_engine import evaluate_patterns, load_pattern_definitions
    from app.graph.contrast_engine import detect_contrasts

    store = normalize_store(cgawatches_com_bundle())
    pattern_defs = load_pattern_definitions(CONFIG_ROOT / "patterns.yaml")
    patterns = evaluate_patterns(store, pattern_defs)
    candidates = build_candidates(store, patterns)
    resolved, _ = detect_and_resolve(candidates)
    contrasts = detect_contrasts(resolved)
    discovered = discover_patterns(store)
    story_candidates = generate_story_candidates(store, resolved, contrasts, discovered)

    plain_evidence_candidate = next(c for c in story_candidates if c.key == "evidence:strong_product_page")
    supports = [e for e in plain_evidence_candidate.edges if e.relation == RelationType.SUPPORTS and e.to == "strong_product_page"]
    assert len(supports) <= 2
