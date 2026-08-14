import type { Edge, Node } from "reactflow";
import type { GraphEdge, GraphNode, RendererContract } from "@/lib/contract/types";
import { computeLayout } from "@/lib/layout";

export interface FlowNodeData {
  node: GraphNode;
  onStoryPath: boolean;
  storyPathOrder: number; // index within story_path, -1 if not on it
  // Display-only fields set at render time by StoryGraph (playback reveal
  // state, hover-driven focus). Never part of the backend contract.
  __revealed?: boolean;
  __dimmed?: boolean;
}

export interface FlowEdgeData {
  edge: GraphEdge;
  onStoryPath: boolean;
  __revealed?: boolean;
  __dimmed?: boolean;
}

export interface AdaptedGraph {
  nodes: Node<FlowNodeData>[];
  edges: Edge<FlowEdgeData>[];
}

/**
 * `rendererContractToFlow()` — the single seam between the backend
 * contract and React Flow (spec section 34). Nothing here infers
 * direction, importance, grouping, or ordering: every visual fact comes
 * straight from the contract's `graph_story` and `render` fields. If
 * React Flow is ever swapped out, only this file (and the *Canvas
 * component that consumes its output) should need to change.
 */
export function rendererContractToFlow(contract: RendererContract): AdaptedGraph {
  const { graph_story } = contract;
  const storyPathIndex = new Map<string, number>();
  graph_story.story_path.forEach((id, i) => storyPathIndex.set(id, i));

  const positions = computeLayout(graph_story.nodes, graph_story.clusters, graph_story.layout_hint);
  const positionById = new Map(positions.map((p) => [p.id, p]));

  const nodes: Node<FlowNodeData>[] = graph_story.nodes.map((n) => {
    const pos = positionById.get(n.id) ?? { x: 0, y: 0 };
    return {
      id: n.id,
      type: nodeTypeForGroup(n.render?.group),
      position: { x: pos.x, y: pos.y },
      data: {
        node: n,
        onStoryPath: storyPathIndex.has(n.id),
        storyPathOrder: storyPathIndex.get(n.id) ?? -1,
      },
      draggable: true,
      connectable: false,
    };
  });

  const edges: Edge<FlowEdgeData>[] = graph_story.edges.map((e) => {
    const onStoryPath = storyPathIndex.has(e.from) && storyPathIndex.has(e.to);
    return {
      id: e.id,
      source: e.from, // canonical direction straight from backend `from`
      target: e.to, // ...and `to`. Never swapped, never inferred.
      type: onStoryPath ? "storyPath" : "intelligence",
      data: { edge: e, onStoryPath },
      label: undefined,
    };
  });

  return { nodes, edges };
}

const GROUP_NODE_TYPE: Record<string, string> = {
  STORE: "context",
  OBSERVATION: "context",
  EVIDENCE: "evidence",
  STRENGTH: "strength",
  WEAKNESS: "weakness",
  PATTERN: "pattern",
  RISK: "risk",
  OPPORTUNITY: "opportunity",
  RECOMMENDATION: "recommendation",
  CONTEXT: "context",
};

function nodeTypeForGroup(group: string | undefined): string {
  if (!group) return "context";
  return GROUP_NODE_TYPE[group] ?? "context";
}
