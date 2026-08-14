/**
 * TypeScript mirror of the backend's V5 "Social Story Renderer Contract"
 * (app/content/renderer_contract.py + app/schemas/insight.py).
 *
 * This file is the ONLY place the shape of backend data is declared.
 * Nothing downstream (adapter, layout, components) may invent fields that
 * are not listed here — if a visual need isn't covered by the contract,
 * that's a backend gap, not something the frontend should infer around.
 */

export const SUPPORTED_RENDERER_CONTRACT_VERSION = "1.0";

export type SemanticGroup =
  | "STORE"
  | "OBSERVATION"
  | "EVIDENCE"
  | "STRENGTH"
  | "WEAKNESS"
  | "PATTERN"
  | "RISK"
  | "OPPORTUNITY"
  | "RECOMMENDATION"
  | "CONTEXT";

export type EdgeRelation =
  | "SUPPORTS"
  | "CONTRASTS_WITH"
  | "INDICATES"
  | "RECOMMENDS"
  | "REQUIRES_ACTION"
  | "MAY_CAUSE"
  | "WEAKENS"
  | "STRENGTHENS"
  | "BELONGS_TO"
  | "HAS"
  | "USES"
  | "EVIDENCED_BY"
  | "RELATED_TO";

export type EmphasisLevel = "high" | "normal" | "low";

export interface RenderNodeMeta {
  group: SemanticGroup;
  importance: number; // 0-100, backend-computed. Frontend must never alter.
  depth: number; // 0=evidence .. higher=derived/insight/pattern
  compact_label: string;
  value_label: string | null;
  emphasis: EmphasisLevel;
}

export interface RenderEdgeMeta {
  importance: number;
  animated: boolean; // metadata only — frontend decides how to render "animated"
  emphasis: EmphasisLevel;
}

export interface GraphNode {
  id: string;
  label: string;
  source: string;
  semantic_type: string;
  confidence: number;
  evidence_refs: string[];
  derived: boolean;
  derived_from: string[];
  render: RenderNodeMeta | null;
}

export interface GraphEdge {
  id: string;
  from: string;
  relation: EdgeRelation | string;
  to: string;
  confidence: number;
  render: RenderEdgeMeta | null;
}

export type StoryBeatType =
  | "CONTEXT_REVEAL"
  | "EVIDENCE_REVEAL"
  | "CONNECTION_REVEAL"
  | "PATTERN_FORMATION"
  | "CONTRAST_REVEAL"
  | "INSIGHT_REVEAL"
  | "RECOMMENDATION_REVEAL"
  | "FINAL_SUMMARY";

export interface StoryBeat {
  order: number;
  type: StoryBeatType | string;
  node_ids: string[];
}

export interface GraphCluster {
  id: string;
  label: string;
  node_ids: string[];
}

export type LayoutMode = "layered" | "radial" | "clustered";
export type LayoutDirection = "LR" | "TB";
export type LayoutDensity = "compact" | "normal" | "dense";

export interface LayoutHint {
  mode: LayoutMode | string;
  direction: LayoutDirection | string;
  density: LayoutDensity | string;
}

export interface GraphStory {
  nodes: GraphNode[];
  edges: GraphEdge[];
  story_path: string[];
  story_beats: StoryBeat[];
  clusters: GraphCluster[];
  layout_hint: LayoutHint;
}

export interface PrimaryPatternRef {
  pattern_id: string;
  confidence: number;
  alignment_score: number;
}

export interface SecondaryPattern {
  pattern_id: string;
  confidence: number;
}

export interface ContractScores {
  social: number;
  graph_quality: number;
  story_candidate: number;
  novelty: number;
  story_pattern_alignment: number;
}

export interface PublishabilityInfo {
  label: string;
  code?: string;
  summary?: string;
}

export type StoryState =
  | "NO_DATA"
  | "INSUFFICIENT_DATA"
  | "OBSERVATION_ONLY"
  | "DIAGNOSIS_FOUND"
  | "RELATIONSHIP_FOUND"
  | "STORY_FOUND"
  | string;

export type ViewMode = "STORY" | "EXPLORE";

export interface RendererContract {
  renderer_contract_version: string;
  store: string;
  view_mode: ViewMode | string;
  story_state: StoryState;
  story_archetype: string | null;
  headline: string | null;
  hook: string | null;
  graph_story: GraphStory;
  key_insight: string | null;
  primary_pattern: PrimaryPatternRef | null;
  secondary_patterns: SecondaryPattern[];
  scores: ContractScores;
  publishability: PublishabilityInfo;
  story_fingerprint: string;
}
