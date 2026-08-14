import pytest

from app.scoring.social_score import load_social_score_weights
from tests.fixtures.sample_bundles import (
    blueprint_real_insight_bundle,
    bingeknitting_mx_bundle,
    complete_high_integrity_bundle,
)
from tests.pipeline_helper import CONFIG_ROOT, run_pipeline


def test_weights_sum_to_one():
    weights = load_social_score_weights(CONFIG_ROOT / "social_score.yaml")
    total = sum(weights.as_dict().values())
    assert total == pytest.approx(1.0, abs=0.02)


def test_social_score_is_higher_for_richer_story():
    rich_score = run_pipeline(blueprint_real_insight_bundle()).social_score
    thin_score = run_pipeline(bingeknitting_mx_bundle()).social_score
    assert rich_score > thin_score


def test_social_score_is_bounded_0_100():
    score = run_pipeline(complete_high_integrity_bundle()).social_score
    assert 0 <= score <= 100


def test_social_score_rewards_story_tension():
    result = run_pipeline(blueprint_real_insight_bundle())
    with_tension = result.social_score

    from app.scoring.social_score import compute_social_score

    weights = load_social_score_weights(CONFIG_ROOT / "social_score.yaml")
    no_tension = result.tension.model_copy(update={"type": None, "score": 0.0})
    no_tension_score = compute_social_score(
        result.store,
        result.patterns,
        result.graph_result.nodes,
        result.key_insight,
        no_tension,
        [],  # no contrasts either, consistent with zero tension
        result.graph_result.edge_trace,
        weights,
    )
    assert with_tension >= no_tension_score
