import type { ExploreCluster, ExploreEdge, ExploreNode } from "@/lib/contract/exploreTypes";

export const CLUSTER_AGGREGATE_PREFIX = "cluster-aggregate:";

export function clusterAggregateId(clusterId: string): string {
  return `${CLUSTER_AGGREGATE_PREFIX}${clusterId}`;
}

export function isClusterAggregateNode(nodeId: string): boolean {
  return nodeId.startsWith(CLUSTER_AGGREGATE_PREFIX);
}

export interface CollapseResult {
  nodes: ExploreNode[];
  edges: ExploreEdge[];
}

/**
 * Cluster collapse/expand (spec sections 13-14). Collapsing a cluster
 * replaces its member nodes with ONE synthetic "aggregate" node flagged
 * `render.visual_only = true` — a pure UI abstraction, never a real
 * intelligence claim, never something a caller should feed into story
 * generation or semantic reasoning. Edges that crossed the cluster
 * boundary are re-pointed at the aggregate node (deduplicated); edges
 * fully inside the collapsed cluster are dropped from view (they return
 * automatically on expand, since we operate on the ORIGINAL node/edge
 * arrays every time — nothing is destroyed).
 */
export function applyClusterCollapse(
  nodes: ExploreNode[],
  edges: ExploreEdge[],
  clusters: ExploreCluster[],
  collapsedClusterIds: Set<string>
): CollapseResult {
  if (collapsedClusterIds.size === 0) return { nodes, edges };

  const memberToCluster = new Map<string, string>();
  const clusterById = new Map(clusters.map((c) => [c.id, c]));
  for (const clusterId of collapsedClusterIds) {
    const cluster = clusterById.get(clusterId);
    if (!cluster) continue;
    for (const nodeId of cluster.node_ids) memberToCluster.set(nodeId, clusterId);
  }

  const resultNodes: ExploreNode[] = [];
  for (const n of nodes) {
    if (!memberToCluster.has(n.id)) resultNodes.push(n);
  }
  for (const clusterId of collapsedClusterIds) {
    const cluster = clusterById.get(clusterId);
    if (!cluster) continue;
    const memberIds = new Set(cluster.node_ids);
    const importances = nodes.filter((n) => memberIds.has(n.id)).map((n) => n.render?.importance ?? 0);
    const maxImportance = importances.length > 0 ? Math.max(...importances) : 40;
    resultNodes.push({
      id: clusterAggregateId(clusterId),
      label: `${cluster.label} · ${cluster.node_ids.length}`,
      source: "ui",
      semantic_type: "CLUSTER_AGGREGATE",
      confidence: 0,
      cluster_id: clusterId,
      evidence_refs: [],
      derived: false,
      derived_from: [],
      render: {
        group: "CONTEXT",
        importance: maxImportance,
        emphasis: "normal",
        compact_label: `${cluster.label} · ${cluster.node_ids.length}`,
        value_label: null,
        visual_only: true,
      },
    });
  }

  const resultEdges: ExploreEdge[] = [];
  const seenEdgeKeys = new Set<string>();
  for (const e of edges) {
    const fromCluster = memberToCluster.get(e.from);
    const toCluster = memberToCluster.get(e.to);
    if (fromCluster && toCluster && fromCluster === toCluster) continue; // fully internal — hidden while collapsed
    const from = fromCluster ? clusterAggregateId(fromCluster) : e.from;
    const to = toCluster ? clusterAggregateId(toCluster) : e.to;
    if (from === to) continue; // both ends collapsed into the same aggregate
    const key = `${from}->${to}`;
    if (seenEdgeKeys.has(key)) continue; // dedup bundled cross-cluster edges
    seenEdgeKeys.add(key);
    resultEdges.push({ ...e, id: `agg:${e.id}`, from, to });
  }

  return { nodes: resultNodes, edges: resultEdges };
}
