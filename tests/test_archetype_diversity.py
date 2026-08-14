"""
V4 spec section 9-10: story_archetype classification into the 12 defined
categories, plus a diversity penalty applied when one archetype has
dominated the recent publish history (e.g. 7 of the last 10 being
STRENGTH_PROOF should lower priority for a new STRENGTH_PROOF candidate).
"""
from __future__ import annotations

from app.graph.novelty_engine import archetype_diversity_penalty
from app.schemas.insight import STORY_ARCHETYPES
from tests.fixtures.sample_bundles import cgawatches_com_bundle
from tests.pipeline_helper import run_pipeline

_CONFIG = {"lookback": 10, "overrepresented_threshold": 4, "penalty": 15}


def test_winning_archetype_is_one_of_the_defined_categories():
    result = run_pipeline(cgawatches_com_bundle())
    winner = result.selection.winner
    assert winner is not None
    assert winner.archetype in STORY_ARCHETYPES


def test_no_penalty_with_empty_history():
    assert archetype_diversity_penalty("STRENGTH_PROOF", [], _CONFIG) == 0


def test_no_penalty_when_under_threshold():
    history = [{"archetype": "STRENGTH_PROOF"}] * 3 + [{"archetype": "CONTRAST"}] * 7
    assert archetype_diversity_penalty("STRENGTH_PROOF", history, _CONFIG) == 0


def test_penalty_applied_when_archetype_overrepresented():
    history = [{"archetype": "STRENGTH_PROOF"}] * 7 + [{"archetype": "CONTRAST"}] * 3
    assert archetype_diversity_penalty("STRENGTH_PROOF", history, _CONFIG) == -15


def test_only_lookback_window_considered():
    # Overrepresentation happened long ago, outside the lookback window --
    # should no longer be penalized.
    history = [{"archetype": "STRENGTH_PROOF"}] * 7 + [{"archetype": "CONTRAST"}] * 10
    assert archetype_diversity_penalty("STRENGTH_PROOF", history, _CONFIG) == 0


def test_none_archetype_never_penalized():
    history = [{"archetype": "STRENGTH_PROOF"}] * 10
    assert archetype_diversity_penalty(None, history, _CONFIG) == 0
