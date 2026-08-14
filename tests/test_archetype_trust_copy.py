"""
V5 spec sections 8, 10: the TRUST_GAP archetype's copy family -- "The
storefront has a trust gap." / evidence-safe variants, never claiming
anything the evidence doesn't support. Dromedairy regression (spec
section 32).
"""
from __future__ import annotations

from app.content.archetype_copy import generate_archetype_copy
from tests.fixtures.sample_bundles import dromedairy_us_bundle
from tests.pipeline_helper import run_pipeline


def test_dromedairy_headline_is_trust_gap_flavored():
    result = run_pipeline(dromedairy_us_bundle())
    assert result.content.story_archetype == "TRUST_GAP"
    assert result.content.headline is not None
    assert "trust" in result.content.headline.lower()


def test_dromedairy_hook_matches_trust_gap_family():
    result = run_pipeline(dromedairy_us_bundle())
    assert result.content.hook == "The product may be there, but the trust infrastructure is still thin."


def test_trust_gap_copy_never_fabricates_claims_beyond_evidence():
    result = run_pipeline(dromedairy_us_bundle())
    # Every fact referenced by the copy engine must trace back to a real
    # evidence field on the winning story's nodes.
    winner = result.selection.winner
    real_fields = {f.field for n in winner.nodes for f in n.evidence}
    copy = generate_archetype_copy(
        archetype="TRUST_GAP",
        key_insight=winner.primary,
        winner=winner,
        primary_pattern=None,
        fingerprint=result.content.story_fingerprint,
    )
    for ref in copy.copy_evidence_refs:
        if ref.startswith("Pattern."):
            continue
        field = ref.split(".", 1)[1]
        assert field in real_fields


def test_trust_gap_headline_returns_none_without_a_winner():
    copy = generate_archetype_copy(
        archetype="TRUST_GAP", key_insight=None, winner=None, primary_pattern=None, fingerprint="x"
    )
    assert copy.headline is None
    assert copy.hook is None
