from app.graph.story_tension import compute_story_tension
from app.schemas.insight import Contrast


def _contrast(type_, score=80.0):
    return Contrast(type=type_, left="a", right="b", score=score, evidence=["x=1", "y=2"])


def test_no_contrast_means_zero_tension():
    tension = compute_story_tension([])
    assert tension.type is None
    assert tension.score == 0.0


def test_contrast_produces_nonzero_tension_and_mapped_type():
    tension = compute_story_tension([_contrast("GOOD_PRODUCT_PAGE_WEAK_TRUST", 82.0)])
    assert tension.type == "TRUST_VS_CONVERSION"
    assert tension.score == 82.0


def test_unmapped_contrast_type_falls_back_to_strong_vs_weak():
    tension = compute_story_tension([_contrast("SOME_NEW_TYPE", 60.0)])
    assert tension.type == "STRONG_VS_WEAK"


def test_picks_the_highest_scoring_contrast():
    low = _contrast("STRONG_REVIEWS_WEAK_CONTACT", 40.0)
    high = _contrast("HIGH_CATALOG_LOW_CONVERSION_SIGNAL", 90.0)
    tension = compute_story_tension([low, high])
    assert tension.score == 90.0
    assert tension.type == "ACTIVITY_VS_FOUNDATION"
