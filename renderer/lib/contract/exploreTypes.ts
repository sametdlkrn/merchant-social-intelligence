/**
 * Explore contract types (V7 spec section 3). A separate, additive
 * contract shape for the high-density network view — it does NOT replace
 * or modify the V5/V6 STORY renderer contract (`lib/contract/types.ts`).
 * No real backend Explore endpoint exists yet, so V7 runs entirely on
 * fixtures (`lib/fixtures/explore/`), but the shape here is what a future
 * backend endpoint should return.
 */
import type { EdgeRelation, EmphasisLevel, RenderEdgeMeta, SemanticGroup } from "./types";

export const SUPPORTED_EXPLORE_CONTRACT_VERSION = "1.1";

/**
 * The strict two-value view mode union (V7 spec section 2). The STORY
 * contract's own `view_mode` field stays typed as `"STORY" | "EXPLORE" |
 * string` in `lib/contract/types.ts` for backend forward-compatibility
 * (V6 behavior, unchanged) — this is the tightened type the *frontend's
 * own* mode switch (`GraphWorkspace`) is written against.
 */
export type StrictViewMode = "STORY" | "EXPLORE";

export type ExploreScopeType = "merchant" | "category" | "market" | "global";

export interface ExploreScope {
  type: ExploreScopeType;
  id: string;
  label: string;
}

/**
 * Cluster taxonomy (spec section 11). Backend-provided cluster `id`s are
 * free-form strings — this list is only the starter/reference taxonomy
 * used by V7's own fixtures. The frontend never invents a cluster that
 * isn't present in `clusters[]`.
 */
export const CLUSTER_TAXONOMY = [
  "MERCHANT",
  "PRODUCT",
  "CATEGORY",
  "TRUST",
  "CONVERSION",
  "PRODUCT_EXPERIENCE",
  "TECHNOLOGY",
  "SOCIAL_PROOF",
  "ADS",
  "PATTERN",
  "RISK",
  "OPPORTUNITY",
  "RECOMMENDATION",
] as const;
export type ClusterTaxonomyKey = (typeof CLUSTER_TAXONOMY)[number];

export interface ExploreNodeRenderMeta {
  group: SemanticGroup;
  importance: number;
  emphasis: EmphasisLevel;
  compact_label: string;
  value_label: string | null;
  /** UI-abstraction node representing a collapsed cluster. Never a real
   * intelligence claim, never fed into story generation (spec 14). */
  visual_only?: boolean;
}

export interface ExploreNode {
  id: string;
  label: string;
  source: string;
  semantic_type: string;
  confidence: number;
  cluster_id: string | null;
  evidence_refs: string[];
  derived: boolean;
  derived_from: string[];
  /** Present only on cross-store/category-scope graphs. */
  merchant?: string | null;
  render: ExploreNodeRenderMeta | null;
  /** Optional temporal fields (spec section 28) — not populated by any
   * real backend yet, purely schema preparation. */
  first_seen?: string | null;
  last_seen?: string | null;
}

export interface ExploreEdge {
  id: string;
  from: string;
  relation: EdgeRelation | string;
  to: string;
  confidence: number;
  render: RenderEdgeMeta | null;
  first_seen?: string | null;
  last_seen?: string | null;
}

export interface ExploreCluster {
  id: string;
  label: string;
  node_ids: string[];
  /** One of CLUSTER_TAXONOMY when it maps to the reference taxonomy;
   * backend is free to send others. */
  taxonomy_key?: ClusterTaxonomyKey | string;
}

export interface ExploreLayoutHint {
  mode: "clustered" | "layered" | "radial" | string;
  density: "compact" | "normal" | "dense" | string;
}

export interface ExploreMetrics {
  node_count?: number;
  edge_count?: number;
  cluster_count?: number;
  [key: string]: number | undefined;
}

/**
 * Optional: if this Explore scope corresponds to an existing V5/V6 STORY
 * contract, the backend can point to it so "View as Story" / "Show Story
 * Path" don't require the frontend to infer a story — they just switch to
 * (or overlay) contract data that already exists (spec sections 26, 53).
 */
export interface ExploreStoryRef {
  story_fixture_key: string; // dev-only fixture lookup key
  story_path: string[];
  story_beats_ref?: string; // reserved for a future direct beats payload
}

export interface ExploreContract {
  renderer_contract_version: string;
  view_mode: "EXPLORE";
  graph_id: string;
  scope: ExploreScope;
  nodes: ExploreNode[];
  edges: ExploreEdge[];
  clusters: ExploreCluster[];
  metrics: ExploreMetrics;
  layout_hint: ExploreLayoutHint;
  story_ref?: ExploreStoryRef | null;
}
