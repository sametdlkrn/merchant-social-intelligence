from app.content.publish_sanitizer import sanitize_for_publish
from app.schemas.insight import (
    ContentOutput,
    EvidenceItem,
    GraphStory,
    Recommendation,
    SemanticType,
    StoryEdge,
    StoryNode,
    StoryState,
    StoryTension,
)


def _sample_content() -> ContentOutput:
    return ContentOutput(
        store="example.com",
        story_state=StoryState.STORY_FOUND,
        social_score=87.5,
        graph_quality_score=91.0,
        headline="Strong product page. Weak trust layer.",
        hook="The storefront looks polished, but the trust structure tells another story.",
        primary_pattern="LOW_PRODUCT_HIGH_ADS",
        story_tension=StoryTension(type="TRUST_VS_CONVERSION", score=82.0),
        graph_story=GraphStory(
            nodes=[
                StoryNode(id="product_count", label="3 Products", source="StoreRadar", semantic_type=SemanticType.OBSERVED),
                StoryNode(id="strong_product_page", label="Strong Product Page", source="StoreDoctor", semantic_type=SemanticType.STRENGTH),
                StoryNode(id="weak_trust_layer", label="Weak Trust Layer", source="StoreDoctor", semantic_type=SemanticType.WEAKNESS),
            ],
            edges=[StoryEdge(from_="strong_product_page", relation="CONTRASTS_WITH", to="weak_trust_layer")],
        ),
        key_insight="Weak Trust Layer",
        observations=["3 Products"],
        recommendations=[Recommendation(label="Clarify product promise", source="Blueprint", confidence=0.9)],
        evidence=[
            EvidenceItem(field="refund_policy", value=False, source="StoreDoctor"),
            EvidenceItem(field="contact_email", value="leak@example.com", source="StoreDoctor"),
        ],
        metadata={"node_count": 3, "edge_count": 1},
        publishability="HIGH_PRIORITY",
        recommended_format={"X": "single_graph"},
        story_fingerprint="abc123",
        contradiction_detected=False,
    )


def test_sanitizer_redacts_emails_in_evidence():
    sanitized = sanitize_for_publish(_sample_content())
    joined = " ".join(str(e["value"]) for e in sanitized["evidence"])
    assert "leak@example.com" not in joined
    assert "[redacted-email]" in joined


def test_sanitizer_edges_use_from_to_relation_confidence_keys():
    sanitized = sanitize_for_publish(_sample_content())
    edge = sanitized["graph_story"]["edges"][0]
    assert edge["from"] == "strong_product_page"
    assert edge["to"] == "weak_trust_layer"
    assert edge["relation"] == "CONTRASTS_WITH"
    assert "confidence" in edge


def test_sanitizer_recommendations_reduced_to_plain_labels():
    sanitized = sanitize_for_publish(_sample_content())
    assert sanitized["recommendations"] == ["Clarify product promise"]


def test_sanitizer_output_has_only_expected_top_level_keys():
    sanitized = sanitize_for_publish(_sample_content())
    expected = {
        "store",
        "view_mode",
        "story_state",
        "story_archetype",
        "social_score",
        "graph_quality_score",
        "story_candidate_score",
        "novelty_score",
        "story_pattern_alignment_score",
        "headline",
        "hook",
        "primary_pattern",
        "secondary_patterns",
        "story_tension",
        "graph_story",
        "key_insight",
        "patterns",
        "observations",
        "recommendations",
        "evidence",
        "metadata",
        "publishability",
        "publishability_reason",
        "recommended_format",
        "story_fingerprint",
        "contradiction_detected",
    }
    assert set(sanitized.keys()) == expected


def test_sanitizer_metadata_only_has_structural_counters():
    sanitized = sanitize_for_publish(_sample_content())
    assert set(sanitized["metadata"].keys()) == {"node_count", "edge_count"}
