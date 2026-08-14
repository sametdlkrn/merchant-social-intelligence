import type { Edge, Node } from "reactflow";
import type { ExploreCluster, ExploreEdge, ExploreNode } from "@/lib/contract/exploreTypes";
import { exploreClusteredLayout, type ClusterRegion } from "@/lib/layout/exploreClusteredLayout";
import { isClusterAggregateNode } from "@/lib/explore/clusterCollapse";

export interface ExploreFlowNodeData {
  node: ExploreNode;
  isAggregate: boolean;
  // Display-only fields, set at render time by ExploreGraph (filters,
  // focus mode, search, path finder, story overlay). Never part of the
  // contract.
  __hidden?: boolean;
  __dimmed?: boolean;
  __highlighted?: boolean;
}

export interface ExploreFlowEdgeData {
  edge: ExploreEdge;
  __hidden?: boolean;
  __dimmed?: boolean;
  __highlighted?: boolean;
}

export interface AdaptedExploreGraph {
  nodes: Node<ExploreFlowNodeData>[];
  edges: Edge<ExploreFlowEdgeData>[];
  regions: ClusterRegion[];
}

const GROUP_NODE_TYPE: Record<string, string> = {
  STORE: "exploreContext",
  OBSERVATION: "exploreContext",
  EVIDENCE: "exploreEvidence",
  STRENGTH: "exploreStrength",
  WEAKNESS: "exploreWeakness",
  PATTERN: "explorePattern",
  RISK: "exploreRisk",
  OPPORTUNITY: "exploreOpportunity",
  RECOMMENDATION: "exploreRecommendation",
  CONTEXT: "exploreContext",
};

function nodeTypeFor(node: ExploreNode): string {
  if (node.render?.visual_only) return "clusterAggregate";
  return GROUP_NODE_TYPE[node.render?.group ?? "CONTEXT"] ?? "exploreContext";
}

/**
 * `exploreContractToFlow()` — the Explore-mode counterpart of V6's
 * `rendererContractToFlow()` (spec section 34's adapter pattern, extended
 * rather than modified). Takes already-collapsed/already-filtered node and
 * edge arrays (callers apply `applyClusterCollapse` + the filter modules
 * in `lib/explore/` BEFORE calling this) and a deterministic clustered
 * layout — no semantic inference happens here, only shape translation.
 */
export function exploreContractToFlow(nodes: ExploreNode[], edges: ExploreEdge[], clusters: ExploreCluster[]): AdaptedExploreGraph {
  const { positions, regions } = exploreClusteredLayout(nodes, clusters);
  const positionById = new Map(positions.map((p) => [p.id, p]));

  const flowNodes: Node<ExploreFlowNodeData>[] = nodes.map((n) => {
    const pos = positionById.get(n.id) ?? { x: 0, y: 0 };
    return {
      id: n.id,
      type: nodeTypeFor(n),
      position: { x: pos.x, y: pos.y },
      data: { node: n, isAggregate: isClusterAggregateNode(n.id) },
      draggable: true,
      connectable: false,
    };
  });

  const flowEdges: Edge<ExploreFlowEdgeData>[] = edges.map((e) => ({
    id: e.id,
    source: e.from,
    target: e.to,
    type: "exploreEdge",
    data: { edge: e },
  }));

  return { nodes: flowNodes, edges: flowEdges, regions };
}
