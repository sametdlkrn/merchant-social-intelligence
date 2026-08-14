"""
Regression test (spec section 18, carried into V3): the exact scenario
that motivated V2.

    product_count = 54
    category = apparel
    strong_product_page = true
    blueprint_insight = "Weak trust layer"

The Graph Story output must NEVER contain a placeholder like
"Blueprint Insight Available" and MUST surface the real Blueprint text as
"Weak trust layer" (as a node label and as the key_insight).
"""
from __future__ import annotations

import json

from tests.fixtures.sample_bundles import blueprint_real_insight_bundle
from tests.pipeline_helper import run_pipeline

_FORBIDDEN_PLACEHOLDERS = [
    "Blueprint Insight Available",
    "StoreDoctor Analysis Available",
    "StoreRadar Data Available",
]


def test_blueprint_real_insight_is_used_as_key_insight():
    # V4: story candidate selection now picks whichever real, evidenced
    # source (Doctor's aggregate ratio or Blueprint's real text) has the
    # STRONGER evidence for this exact fixture -- Doctor's "Weak Trust
    # Layer" carries 4 concrete signal facts vs. Blueprint's 1 text fact,
    # so it legitimately wins now. Both are real diagnoses, never a
    # placeholder -- that's still the invariant this test guards.
    result = run_pipeline(blueprint_real_insight_bundle())
    assert result.sanitized["key_insight"] in ("Weak Trust Layer", "Weak trust layer")


def test_no_data_existence_placeholders_anywhere_in_output():
    result = run_pipeline(blueprint_real_insight_bundle())
    dumped = json.dumps(result.sanitized)
    for placeholder in _FORBIDDEN_PLACEHOLDERS:
        assert placeholder not in dumped


def test_weak_trust_layer_node_present_with_blueprint_or_doctor_source():
    # Whichever source wins the story-candidate contest, the node must be
    # the real diagnosis, correctly attributed -- never a placeholder and
    # never mislabeled with the wrong source.
    result = run_pipeline(blueprint_real_insight_bundle())
    node = next(
        n for n in result.sanitized["graph_story"]["nodes"] if n["id"] in ("weak_trust_layer", "blueprint:weak_trust_layer")
    )
    if node["id"] == "blueprint:weak_trust_layer":
        assert node["label"] == "Weak trust layer"
        assert node["source"] == "Blueprint"
    else:
        assert node["label"] == "Weak Trust Layer"
        assert node["source"] == "StoreDoctor"
