"""
Insight, pattern, and Graph Story V3 schemas.

V3 change from V2: nodes/candidates now carry a `SemanticType` (what KIND
of claim this is — a diagnosis, a strength, a weakness, a recommendation,
...) instead of just OBSERVED/DIAGNOSED/INFERRED. Edges carry `confidence`
+ `reason`. A `StoryState` gates whether a headline/hook/key_insight may
even be produced. `InsightType` (OBSERVED/DIAGNOSED/INFERRED) is kept
as-is for the physical STORE graph (app/graph/builder.py,
app/insights/insight_engine.py) — it is a different, coarser concept than
SemanticType and V3 does not touch that path.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class InsightType(str, Enum):
    """Coarse OBSERVED/DIAGNOSED/INFERRED tag — used only by the physical
    STORE graph (app/graph/builder.py, app/insights/insight_engine.py)."""

    OBSERVED = "OBSERVED"
    DIAGNOSED = "DIAGNOSED"
    INFERRED = "INFERRED"


class Insight(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: InsightType
    title: str
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[str] = Field(default_factory=list)


class PatternMatch(BaseModel):
    """A rule-based pattern that matched for a given store."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    description: str
    evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    social_relevance: float = Field(ge=0.0, le=1.0)


class SemanticType(str, Enum):
    """
    What KIND of claim a Graph Story V3 node/candidate is. Distinct from
    (and finer-grained than) InsightType. Every candidate gets exactly one
    of these — see app/insights/blueprint_classifier.py,
    app/insights/storedoctor_classifier.py, app/insights/evidence_engine.py.
    """

    OBSERVED = "OBSERVED"
    DIAGNOSIS = "DIAGNOSIS"
    INFERENCE = "INFERENCE"
    RECOMMENDATION = "RECOMMENDATION"
    RISK = "RISK"
    OPPORTUNITY = "OPPORTUNITY"
    STRENGTH = "STRENGTH"
    WEAKNESS = "WEAKNESS"
    PATTERN = "PATTERN"
    CATEGORY = "CATEGORY"
    CONTEXT = "CONTEXT"
    # V4 (spec section 16): a node compressed from multiple corroborating
    # evidence facts that all support the same underlying claim (e.g. "Rich
    # Product Content" derived from gallery_image_count/has_product_gif/
    # has_product_page_faq/benefit_count). Never created without real
    # supporting evidence -- see app/graph/multi_evidence_compression in
    # app/graph/story_candidates.py.
    DERIVED = "DERIVED"
    UNKNOWN = "UNKNOWN"


# Semantic types a key_insight (and, by extension, a Graph Story's central
# claim) may be drawn from. OBSERVED, RECOMMENDATION, CATEGORY, CONTEXT,
# and UNKNOWN are explicitly excluded — an observation isn't an insight,
# and a recommendation isn't a diagnosis (spec sections 12-13).
KEY_INSIGHT_ELIGIBLE_TYPES = {
    SemanticType.DIAGNOSIS,
    SemanticType.STRENGTH,
    SemanticType.WEAKNESS,
    SemanticType.RISK,
    SemanticType.OPPORTUNITY,
    SemanticType.PATTERN,
    SemanticType.INFERENCE,
    SemanticType.DERIVED,
}


class StoryState(str, Enum):
    """Gates what a Graph Story is allowed to claim — see
    app/graph/story_state.py."""

    NO_DATA = "NO_DATA"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    OBSERVATION_ONLY = "OBSERVATION_ONLY"
    DIAGNOSIS_FOUND = "DIAGNOSIS_FOUND"
    RELATIONSHIP_FOUND = "RELATIONSHIP_FOUND"
    STORY_FOUND = "STORY_FOUND"
    PUBLISHABLE = "PUBLISHABLE"
    HIGH_PRIORITY = "HIGH_PRIORITY"


class RelationType(str, Enum):
    """Semantic edge types for Graph Story V3 (app/graph/relationship_engine.py)."""

    SUPPORTS = "SUPPORTS"
    CONTRASTS_WITH = "CONTRASTS_WITH"
    INDICATES = "INDICATES"
    RECOMMENDS = "RECOMMENDS"
    REQUIRES_ACTION = "REQUIRES_ACTION"
    MAY_CAUSE = "MAY_CAUSE"
    CORRELATES_WITH = "CORRELATES_WITH"
    WEAKENS = "WEAKENS"
    STRENGTHENS = "STRENGTHENS"
    LEADS_TO = "LEADS_TO"
    BELONGS_TO = "BELONGS_TO"
    USES = "USES"
    HAS = "HAS"
    EVIDENCED_BY = "EVIDENCED_BY"
    RELATED_TO = "RELATED_TO"


class EvidenceItem(BaseModel):
    """
    A single, concrete, real data point — never a metadata/system fact
    (node_count, edge_count, etc. belong in `metadata`, not here).
    `supports` optionally names the candidate/node id this evidence backs
    (spec section 7's evidence-to-insight linking).
    """

    model_config = ConfigDict(extra="forbid")

    field: str
    value: Any
    source: str
    supports: Optional[str] = None


class RenderNodeMeta(BaseModel):
    """
    Renderer-ready visual metadata for one StoryNode (V5 spec section 16-19).
    Purely a presentational hint for a future Interactive Intelligence Graph
    Renderer -- it never substitutes for `semantic_type`, and never carries
    an x/y coordinate or a hard-coded color (spec section 42, criterion 9).
    """

    model_config = ConfigDict(extra="forbid")

    group: str = "OBSERVATION"
    importance: float = Field(default=0.0, ge=0.0, le=100.0)
    depth: int = 0
    compact_label: str = ""
    value_label: Optional[str] = None
    emphasis: str = "normal"


class RenderEdgeMeta(BaseModel):
    """Renderer-ready visual metadata for one StoryEdge (V5 spec section 20).
    `animated` is metadata only this round -- no frontend consumes it yet."""

    model_config = ConfigDict(extra="forbid")

    importance: float = Field(default=0.0, ge=0.0, le=100.0)
    animated: bool = False
    emphasis: str = "normal"


class StoryNode(BaseModel):
    """
    A Graph Story node. `label` must describe what the data MEANS
    ("Weak Trust Layer"), never that data exists ("Blueprint Insight
    Available").
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    source: str
    semantic_type: SemanticType
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_refs: list[str] = Field(default_factory=list)
    # V4 multi-evidence compression (spec section 16-17): true when this
    # node was compressed from several corroborating evidence facts rather
    # than being a single StoreDoctor/Blueprint claim. `derived_from` lists
    # the raw facts it was built from, e.g. ["gallery_image_count=8", ...].
    # NO EVIDENCE -> NO DERIVED NODE still applies -- derived_from is never
    # empty when derived=True.
    derived: bool = False
    derived_from: list[str] = Field(default_factory=list)
    # V5 renderer-ready metadata (spec section 16). Optional so any
    # internal StoryNode built without it (rare -- only pre-V5 test
    # fixtures) still validates.
    render: Optional[RenderNodeMeta] = None


class StoryEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    # V5 spec section 20 -- deterministic id, e.g. "e:no_policies:SUPPORTS:weak_trust_layer".
    id: str = ""
    from_: str = Field(alias="from")
    relation: RelationType
    to: str
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    reason: str = ""
    render: Optional[RenderEdgeMeta] = None


class StoryTension(BaseModel):
    """
    0-100 heuristic measuring how much publishable contrast this story
    contains. `type` is None (and score 0) when no contrast could be
    evidenced — we never invent tension.
    """

    model_config = ConfigDict(extra="forbid")

    type: Optional[str] = None
    score: float = Field(default=0.0, ge=0.0, le=100.0)


class Contrast(BaseModel):
    """A detected STRENGTH-vs-WEAKNESS-style contrast (app/graph/contrast_engine.py)."""

    model_config = ConfigDict(extra="forbid")

    type: str
    left: str
    right: str
    score: float = Field(ge=0.0, le=100.0)
    evidence: list[str] = Field(default_factory=list)


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    source: str
    confidence: float = Field(ge=0.0, le=1.0)


class DiscoveredPattern(BaseModel):
    """
    A V4 multi-evidence pattern match (spec section 13-14) -- distinct from
    the older single-boolean-rule `PatternMatch` (app/scoring/pattern_engine.py,
    still used for the physical STORE graph / social_score's pattern_strength
    component). Discovered patterns combine several evidence facts across
    one or more semantic_evidence_clusters.
    """

    model_config = ConfigDict(extra="forbid")

    pattern_id: str
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_evidence: list[str] = Field(default_factory=list)
    semantic_clusters: list[str] = Field(default_factory=list)


# V4 story archetypes (spec section 9) -- what KIND of story this is, used
# for diversity/rotation so a content feed doesn't fill up with the same
# shape of story over and over.
STORY_ARCHETYPES = (
    "STRENGTH_PROOF",
    "WEAKNESS_DIAGNOSIS",
    "CONTRAST",
    "RECOMMENDATION",
    "RISK",
    "OPPORTUNITY",
    "PATTERN",
    "ANOMALY",
    "TECH_STACK",
    "TRUST_GAP",
    "CONVERSION_GAP",
    "PRODUCT_EXPERIENCE",
)


class StoryBeat(BaseModel):
    """
    One narratable "beat" of the story (V5 spec sections 22-23) -- the
    basis for a future motion/animation renderer. `type` is always one of
    the documented beat types (CONTEXT_REVEAL, EVIDENCE_REVEAL,
    CONNECTION_REVEAL, PATTERN_FORMATION, CONTRAST_REVEAL, INSIGHT_REVEAL,
    RECOMMENDATION_REVEAL, FINAL_SUMMARY).
    """

    model_config = ConfigDict(extra="forbid")

    order: int
    type: str
    node_ids: list[str] = Field(default_factory=list)


class StoryCluster(BaseModel):
    """A real semantic-evidence-cluster grouping of 2+ story nodes (V5 spec
    section 24) -- only ever emitted when a genuine shared cluster exists."""

    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    node_ids: list[str] = Field(default_factory=list)


class LayoutHint(BaseModel):
    """
    A layout MODE hint for a future renderer (V5 spec sections 25-26) --
    never a concrete x/y coordinate. `mode` is one of "layered", "radial",
    "clustered".
    """

    model_config = ConfigDict(extra="forbid")

    mode: str = "layered"
    direction: str = "LR"
    density: str = "compact"


class PrimaryPatternRef(BaseModel):
    """The selected primary pattern, with its alignment to the winning
    story (V5 spec section 5) -- `None` at the ContentOutput level when no
    discovered pattern is related enough (spec: explicitly acceptable)."""

    model_config = ConfigDict(extra="forbid")

    pattern_id: str
    confidence: float = Field(ge=0.0, le=1.0)
    alignment_score: float = Field(default=0.0, ge=0.0, le=100.0)


class GraphStory(BaseModel):
    """The 4-7 node, semantically-linked narrative slice of the graph."""

    model_config = ConfigDict(extra="forbid")

    nodes: list[StoryNode] = Field(default_factory=list)
    edges: list[StoryEdge] = Field(default_factory=list)
    # V5 renderer-contract additions (spec sections 21, 22, 24, 25).
    story_path: list[str] = Field(default_factory=list)
    story_beats: list[StoryBeat] = Field(default_factory=list)
    clusters: list[StoryCluster] = Field(default_factory=list)
    layout_hint: LayoutHint = Field(default_factory=LayoutHint)


class ContentOutput(BaseModel):
    """Final structured content payload (pre-sanitization)."""

    model_config = ConfigDict(extra="forbid")

    store: str
    story_state: StoryState
    story_archetype: Optional[str] = None
    social_score: float
    graph_quality_score: float
    story_candidate_score: float = 0.0
    novelty_score: float = 0.0
    headline: Optional[str] = None
    hook: Optional[str] = None
    # `primary_pattern` stays a plain pattern-id string for backward
    # compatibility with V4 callers -- `primary_pattern_ref` (V5, spec
    # section 5) carries the richer {pattern_id, confidence, alignment_score}
    # object the renderer contract exposes as "primary_pattern".
    primary_pattern: Optional[str] = None
    primary_pattern_ref: Optional[PrimaryPatternRef] = None
    secondary_patterns: list[DiscoveredPattern] = Field(default_factory=list)
    story_pattern_alignment_score: float = 0.0
    story_tension: StoryTension
    graph_story: GraphStory
    key_insight: Optional[str] = None
    patterns: list[DiscoveredPattern] = Field(default_factory=list)
    observations: list[str] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    publishability: str
    # V5: this now holds a PUBLISHABILITY_REASON_CODES enum value (spec
    # section 15), not the old V4 lowercase slug. `publishability_reason_detail`
    # carries the full {code, summary, factors} object (spec section 14) --
    # factors are internal/debug (candidate rankings), never required in
    # public output.
    publishability_reason: str = ""
    publishability_reason_detail: dict[str, Any] = Field(default_factory=dict)
    recommended_format: dict[str, str] = Field(default_factory=dict)
    story_fingerprint: str
    contradiction_detected: bool = False
    # V5 renderer contract (spec sections 27-30).
    view_mode: str = "STORY"
    copy_evidence_refs: list[str] = Field(default_factory=list)


# V5 spec section 30: version the renderer contract so a future frontend
# can manage backward compatibility against it.
RENDERER_CONTRACT_VERSION = "1.0"
