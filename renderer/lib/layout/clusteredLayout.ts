import type { GraphCluster, GraphNode } from "@/lib/contract/types";
import type { PositionedNode } from "./layeredLayout";
import { densityFor } from "@/lib/theme/tokens";
import { layeredLayout } from "./layeredLayout";

/**
 * Clustered layout (spec section 15): used for contrast / multi-cluster
 * stories. Each backend `cluster` becomes its own column; nodes that
 * belong to no cluster fall back to a shared "story" column laid out
 * beneath, so a CONTRAST_WITH edge visually reads as two blocks meeting.
 */
export function clusteredLayout(nodes: GraphNode[], clusters: GraphCluster[], density: string): PositionedNode[] {
  const { nodeGapX, nodeGapY } = densityFor(density);
  const nodeById = new Map(nodes.map((n) => [n.id, n]));
  const assigned = new Set<string>();
  const positioned: PositionedNode[] = [];

  const columnCount = Math.max(clusters.length, 1);
  const columnWidth = nodeGapX * 1.3;
  const startX = -((columnCount - 1) * columnWidth) / 2;

  clusters.forEach((cluster, colIndex) => {
    const members = cluster.node_ids.map((id) => nodeById.get(id)).filter((n): n is GraphNode => Boolean(n));
    const sorted = members.slice().sort((a, b) => (b.render?.importance ?? 0) - (a.render?.importance ?? 0));
    const colX = startX + colIndex * columnWidth;
    const laneHeight = (sorted.length - 1) * nodeGapY;
    const startY = -laneHeight / 2;
    sorted.forEach((n, i) => {
      positioned.push({ id: n.id, x: colX, y: startY + i * nodeGapY });
      assigned.add(n.id);
    });
  });

  const unassigned = nodes.filter((n) => !assigned.has(n.id));
  if (unassigned.length > 0) {
    // Nodes outside any cluster (e.g. the contrast/synthesis node itself)
    // sit centered, one lane below the cluster columns.
    const maxLane = Math.max(0, ...clusters.map((c) => c.node_ids.length));
    const belowY = (maxLane / 2 + 1) * nodeGapY;
    const laneWidth = (unassigned.length - 1) * columnWidth;
    const startX2 = -laneWidth / 2;
    unassigned
      .slice()
      .sort((a, b) => (b.render?.importance ?? 0) - (a.render?.importance ?? 0))
      .forEach((n, i) => {
        positioned.push({ id: n.id, x: startX2 + i * columnWidth, y: belowY });
      });
  }

  return positioned.length > 0 ? positioned : layeredLayout(nodes, density, "LR");
}
