from app.insights.ranker import key_insight_score, pick_key_insight
from tests.fixtures.sample_bundles import blueprint_real_insight_bundle, incomplete_bundle
from tests.pipeline_helper import run_pipeline


def test_diagnosed_trust_gap_outranks_plain_strength_when_contrasted():
    """
    V4: key_insight now comes from the WINNING story candidate (see
    app/graph/story_selector.py), not directly from
    app/insights/ranker.py's key_insight_score (that module still exists
    and is still correct in isolation -- see test_pick_key_insight_* below
    -- but no longer drives the main pipeline's selection). For this
    fixture the winner should be the contrast between "Strong Product
    Page" and "Weak Trust Layer" (Doctor's aggregate diagnosis), anchored
    on the gap/weakness side -- never a bare, uncontrasted "Strong Product
    Page".
    """
    result = run_pipeline(blueprint_real_insight_bundle())
    key_insight = result.key_insight
    assert key_insight is not None
    assert key_insight.kind == "weak_trust_layer"
    assert result.selection.winner.contrast is not None


def test_pick_key_insight_returns_none_for_empty_candidates():
    assert pick_key_insight([]) is None


def test_pick_key_insight_handles_thin_data_without_crashing():
    result = run_pipeline(incomplete_bundle())
    assert result.key_insight is None
