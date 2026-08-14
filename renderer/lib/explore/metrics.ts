import type { ExploreEdge, ExploreNode } from "@/lib/contract/exploreTypes";

/**
 * Frontend-computed graph metrics (spec sections 37-38) — explicitly
 * labeled `visual_graph_metric` wherever surfaced in the UI. These are
 * exploration aids (which nodes look structurally central in what's
 * currently loaded), never Merchant Intelligence findings, and never fed
 * back into scoring, story selection, or publishability.
 */
export interface VisualGraphMetrics {
  nodeCount: number;
  edgeCount: number;
  clusterCount: number;
  visibleNodeCount: number;
  visibleEdgeCount: number;
}

export interface VisualDegree {
  degree: number;
  inDegree: number;
  outDegree: number;
}

export function computeVisualDegrees(nodes: ExploreNode[], edges: ExploreEdge[]): Map<string, VisualDegree> {
  const result = new Map<string, VisualDegree>();
  for (const n of nodes) result.set(n.id, { degree: 0, inDegree: 0, outDegree: 0 });
  for (const e of edges) {
    const from = result.get(e.from);
    const to = result.get(e.to);
    if (from) {
      from.outDegree += 1;
      from.degree += 1;
    }
    if (to) {
      to.inDegree += 1;
      to.degree += 1;
    }
  }
  return result;
}
