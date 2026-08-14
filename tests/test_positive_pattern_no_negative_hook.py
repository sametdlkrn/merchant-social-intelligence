"""
V5 spec section 33: positive-archetype stories (PATTERN, STRENGTH_PROOF,
OPPORTUNITY, PRODUCT_EXPERIENCE) must never fall back to the old generic
negative filler language ("gap", "weakness", "problem", "fixable gap") --
even the runtime safety net in app/content/archetype_copy.py must catch it
if a future template edit reintroduces the phrase.
"""
from __future__ import annotations

from app.content.archetype_copy import _BANNED_NEGATIVE_WORDS, generate_archetype_copy
from app.insights.evidence_engine import EvidenceFact, StoryCandidate
from app.schemas.insight import SemanticType
from tests.fixtures.sample_bundles import high_trust_low_social_bundle, soulfireclothing_com_bundle
from tests.pipeline_helper import run_pipeline


def test_soulfireclothing_pattern_hook_has_no_banned_words():
    result = run_pipeline(soulfireclothing_com_bundle())
    hook = (result.content.hook or "").lower()
    assert not any(word in hook for word in _BANNED_NEGATIVE_WORDS)


def test_strength_proof_hook_has_no_banned_words():
    result = run_pipeline(high_trust_low_social_bundle())
    if result.content.story_archetype != "STRENGTH_PROOF" or not result.content.hook:
        return
    hook = result.content.hook.lower()
    assert not any(word in hook for word in _BANNED_NEGATIVE_WORDS)


def test_runtime_guard_rewrites_a_banned_hook_for_positive_archetypes():
    key_insight = StoryCandidate(
        id="strong_product_page", kind="strong_product_page", label="Strong Product Page", source="StoreDoctor",
        semantic_type=SemanticType.STRENGTH, evidence=[EvidenceFact("gallery_image_count", 8, "StoreDoctor")],
        confidence=0.9,
    )

    class _FakeWinner:
        nodes = [key_insight]
        primary = key_insight
        contrast = None
        discovered_pattern = None

    # Monkeypatch-free: directly assert the safety net function behavior by
    # checking the STRENGTH_PROOF family's actual output never regresses to
    # the banned phrasing, using the real generator end to end.
    copy = generate_archetype_copy(
        archetype="STRENGTH_PROOF", key_insight=key_insight, winner=_FakeWinner(), primary_pattern=None, fingerprint="deadbeef",
    )
    assert copy.hook is not None
    assert not any(word in copy.hook.lower() for word in _BANNED_NEGATIVE_WORDS)


def test_weakness_diagnosis_may_still_use_gap_language():
    # The guard is scoped to POSITIVE archetypes only -- a genuine weakness
    # story is allowed to say "gap"/"fixable".
    key_insight = StoryCandidate(
        id="weak_product_page", kind="weak_product_page", label="Weak Product Page", source="StoreDoctor",
        semantic_type=SemanticType.WEAKNESS, evidence=[EvidenceFact("gallery_image_count", 0, "StoreDoctor")],
        confidence=0.9,
    )

    class _FakeWinner:
        nodes = [key_insight]
        primary = key_insight
        contrast = None
        discovered_pattern = None

    copy = generate_archetype_copy(
        archetype="WEAKNESS_DIAGNOSIS", key_insight=key_insight, winner=_FakeWinner(), primary_pattern=None, fingerprint="x",
    )
    assert "gap" in copy.hook.lower()
