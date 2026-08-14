import type { ExploreCluster, ExploreNode } from "@/lib/contract/exploreTypes";
import type { PositionedNode } from "./layeredLayout";

export interface ClusterRegion {
  clusterId: string;
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface ExploreLayoutResult {
  positions: PositionedNode[];
  regions: ClusterRegion[];
}

const GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5)); // ~137.5deg — phyllotaxis packing
const NODE_RADIUS_STEP = 46;
const CLUSTER_PADDING = 60;

/**
 * Deterministic clustered layout for Explore mode (spec sections 43-44).
 * No `Math.random()` and no external force-layout dependency — cluster
 * placement is a deterministic grid (ordered by member count, largest
 * first, so bigger clusters get more breathing room), and within each
 * cluster nodes are packed with a phyllotaxis (sunflower-seed) spiral,
 * which is deterministic yet reads as organic rather than a rigid grid.
 * Re-running layout on the same input always produces the same output —
 * "seeded" in the sense the spec asks for, just without needing a PRNG at
 * all.
 */
export function exploreClusteredLayout(nodes: ExploreNode[], clusters: ExploreCluster[]): ExploreLayoutResult {
  const nodeById = new Map(nodes.map((n) => [n.id, n]));
  const positions: PositionedNode[] = [];
  const regions: ClusterRegion[] = [];

  const orderedClusters = clusters
    .map((c) => ({ cluster: c, members: c.node_ids.filter((id) => nodeById.has(id)) }))
    .sort((a, b) => b.members.length - a.members.length);

  const columns = Math.max(1, Math.ceil(Math.sqrt(orderedClusters.length)));
  const cellSize = 620;

  orderedClusters.forEach(({ cluster, members }, clusterIndex) => {
    const col = clusterIndex % columns;
    const row = Math.floor(clusterIndex / columns);
    const centerX = col * cellSize;
    const centerY = row * cellSize;

    let maxRadius = 90;
    members.forEach((nodeId, i) => {
      const radius = NODE_RADIUS_STEP * Math.sqrt(i + 1);
      const angle = i * GOLDEN_ANGLE;
      const x = centerX + Math.cos(angle) * radius;
      const y = centerY + Math.sin(angle) * radius;
      positions.push({ id: nodeId, x, y });
      maxRadius = Math.max(maxRadius, radius + 90);
    });

    regions.push({
      clusterId: cluster.id,
      x: centerX - maxRadius - CLUSTER_PADDING,
      y: centerY - maxRadius - CLUSTER_PADDING,
      width: (maxRadius + CLUSTER_PADDING) * 2,
      height: (maxRadius + CLUSTER_PADDING) * 2,
    });
  });

  // Any node with no cluster_id (shouldn't normally happen — backend is
  // expected to assign every node to a cluster) still needs a position so
  // it isn't silently dropped.
  const positioned = new Set(positions.map((p) => p.id));
  const orphanCol = columns;
  nodes.forEach((n, i) => {
    if (positioned.has(n.id)) return;
    positions.push({ id: n.id, x: orphanCol * cellSize, y: i * NODE_RADIUS_STEP });
  });

  return { positions, regions };
}
