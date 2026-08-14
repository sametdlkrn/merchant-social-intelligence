from app.content.content_generator import generate_story_fingerprint


def test_fingerprint_is_deterministic():
    a = generate_story_fingerprint("LOW_PRODUCT_HIGH_ADS", "Weak trust layer", ["weak_trust_layer", "strong_product_page"], "GOOD_PRODUCT_BAD_TRUST")
    b = generate_story_fingerprint("LOW_PRODUCT_HIGH_ADS", "Weak trust layer", ["strong_product_page", "weak_trust_layer"], "GOOD_PRODUCT_BAD_TRUST")
    # node kind order shouldn't matter (fingerprint sorts them)
    assert a == b


def test_fingerprint_changes_with_key_insight():
    a = generate_story_fingerprint("LOW_PRODUCT_HIGH_ADS", "Weak trust layer", ["weak_trust_layer"], "GOOD_PRODUCT_BAD_TRUST")
    b = generate_story_fingerprint("LOW_PRODUCT_HIGH_ADS", "Strong trust layer", ["weak_trust_layer"], "GOOD_PRODUCT_BAD_TRUST")
    assert a != b


def test_fingerprint_changes_with_tension_type():
    a = generate_story_fingerprint(None, "Weak trust layer", ["weak_trust_layer"], "GOOD_PRODUCT_BAD_TRUST")
    b = generate_story_fingerprint(None, "Weak trust layer", ["weak_trust_layer"], None)
    assert a != b


def test_fingerprint_is_a_short_hex_string():
    fp = generate_story_fingerprint("X", "Y", ["z"], "STRONG_VS_WEAK")
    assert len(fp) == 16
    int(fp, 16)  # raises if not valid hex
