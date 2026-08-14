"""
V5 spec section 37: grammar/label polish -- "No Policys" (the old bug) must
become "No Policies"; boolean (non-count) fields stay singular ("No Refund
Policy", not "No Refund Policys"); numeric count fields pluralize with
correct English grammar.
"""
from __future__ import annotations

from app.insights.evidence_engine import humanize_field
from app.insights.label_grammar import pluralize_phrase, pluralize_word


def test_pluralize_word_handles_consonant_y():
    assert pluralize_word("Policy") == "Policies"
    assert pluralize_word("Category") == "Categories"


def test_pluralize_word_handles_vowel_y():
    assert pluralize_word("Display") == "Displays"


def test_pluralize_word_handles_sibilant_endings():
    assert pluralize_word("Box") == "Boxes"


def test_pluralize_phrase_only_pluralizes_last_word():
    assert pluralize_phrase("Refund Policy") == "Refund Policies"
    assert pluralize_phrase("Gallery Image") == "Gallery Images"


def test_humanize_field_never_produces_the_old_policys_bug():
    label = humanize_field("refund_policy", False)
    assert label != "No Refund Policys"
    assert "Policys" not in label


def test_humanize_field_boolean_falsy_stays_singular():
    assert humanize_field("refund_policy", False) == "No Refund Policy"
    assert humanize_field("shipping_policy", False) == "No Shipping Policy"


def test_humanize_field_count_falsy_pluralizes_correctly():
    assert humanize_field("gallery_image_count", 0) == "No Gallery Images"


def test_humanize_field_count_present_pluralizes_correctly():
    assert humanize_field("gallery_image_count", 8) == "8 Gallery Images"
    assert humanize_field("benefit_count", 8) == "8 Benefits"
