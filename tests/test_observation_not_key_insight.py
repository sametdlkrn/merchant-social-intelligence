"""
Observation != Insight (spec section 12): "72 Products" is an observation,
never a key_insight, and observations/key_insight are kept in separate
fields.
"""
from __future__ import annotations

from app.schemas.insight import SemanticType
from app.insights.ranker import eligible_for_key_insight, pick_key_insight
from tests.fixtures.sample_bundles import bingeknitting_mx_bundle, blueprint_real_insight_bundle
from tests.pipeline_helper import run_pipeline


def test_observed_and_category_candidates_are_never_key_insight_eligible():
    result = run_pipeline(blueprint_real_insight_bundle())
    eligible = eligible_for_key_insight(result.resolved)
    assert all(c.semantic_type not in (SemanticType.OBSERVED, SemanticType.CATEGORY) for c in eligible)


def test_product_count_observation_never_becomes_key_insight():
    result = run_pipeline(blueprint_real_insight_bundle())
    product_count_candidate = next(c for c in result.resolved if c.kind == "product_count")
    assert pick_key_insight([product_count_candidate]) is None


def test_bingeknitting_has_observations_but_no_key_insight():
    result = run_pipeline(bingeknitting_mx_bundle())
    assert result.sanitized["observations"]
    assert any("72" in o for o in result.sanitized["observations"])
    assert result.sanitized["key_insight"] is None
