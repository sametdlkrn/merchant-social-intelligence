import type { ExploreEdge, ExploreNode } from "@/lib/contract/exploreTypes";
import type { SemanticGroup } from "@/lib/contract/types";

export type ImportanceFilter = "all" | "top25" | "top10" | "critical";
export type EdgeDensityFilter = "ALL" | "IMPORTANT" | "STORY_RELEVANT";

/**
 * Node importance filter (spec section 18) — a pure VISIBILITY filter.
 * It buckets on the backend-provided `render.importance` number; it never
 * computes or overwrites that number, and never deletes graph data —
 * callers just hide what doesn't pass.
 */
export function importanceThresholdFor(nodes: ExploreNode[], filter: ImportanceFilter): number {
  if (filter === "all") return -Infinity;
  const sorted = nodes.map((n) => n.render?.importance ?? 0).sort((a, b) => b - a);
  if (sorted.length === 0) return -Infinity;
  const percentile = filter === "critical" ? 0.05 : filter === "top10" ? 0.1 : 0.25;
  const idx = Math.max(0, Math.min(sorted.length - 1, Math.floor(sorted.length * percentile) - 1));
  return sorted[idx] ?? sorted[sorted.length - 1];
}

export function nodesPassingImportanceFilter(nodes: ExploreNode[], filter: ImportanceFilter): Set<string> {
  const threshold = importanceThresholdFor(nodes, filter);
  return new Set(nodes.filter((n) => (n.render?.importance ?? 0) >= threshold).map((n) => n.id));
}

/** Semantic group toggle filters (spec section 19). Empty set = show all. */
export function nodesPassingSemanticFilter(nodes: ExploreNode[], activeGroups: Set<SemanticGroup>): Set<string> {
  if (activeGroups.size === 0) return new Set(nodes.map((n) => n.id));
  return new Set(nodes.filter((n) => n.render && activeGroups.has(n.render.group)).map((n) => n.id));
}

/** Source (StoreRadar/StoreDoctor/Blueprint/PatternDiscovery) filter (spec section 20), dev-debug oriented. */
export function nodesPassingSourceFilter(nodes: ExploreNode[], activeSources: Set<string>): Set<string> {
  if (activeSources.size === 0) return new Set(nodes.map((n) => n.id));
  return new Set(nodes.filter((n) => activeSources.has(n.source)).map((n) => n.id));
}

const IMPORTANT_EDGE_THRESHOLD = 50;

/**
 * Edge density filter (spec sections 16-17). Uses `edge.render.importance`
 * straight from the backend contract when present — the frontend never
 * invents an importance score to filter by.
 */
export function edgesPassingDensityFilter(edges: ExploreEdge[], filter: EdgeDensityFilter, storyPathEdgeIds: Set<string>): ExploreEdge[] {
  switch (filter) {
    case "ALL":
      return edges;
    case "STORY_RELEVANT":
      return edges.filter((e) => storyPathEdgeIds.has(e.id));
    case "IMPORTANT":
    default:
      return edges.filter((e) => (e.render?.importance ?? 100) >= IMPORTANT_EDGE_THRESHOLD);
  }
}
