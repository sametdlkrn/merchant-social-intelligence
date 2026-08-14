import type { GraphNode } from "@/lib/contract/types";
import { densityFor } from "@/lib/theme/tokens";

export interface PositionedNode {
  id: string;
  x: number;
  y: number;
}

/**
 * Deterministic layered layout (spec sections 11-13). X position comes
 * from backend `render.depth` (never guessed by the frontend); nodes that
 * share a depth are stacked on the Y axis, ordered by descending
 * `render.importance` so the strongest signal in a layer sits nearest the
 * story's vertical center. No overlap: each depth "lane" is spaced by the
 * density-derived gap.
 */
export function layeredLayout(nodes: GraphNode[], density: string, direction: string): PositionedNode[] {
  const { nodeGapX, nodeGapY } = densityFor(density);
  const byDepth = new Map<number, GraphNode[]>();
  for (const n of nodes) {
    const depth = n.render?.depth ?? 0;
    if (!byDepth.has(depth)) byDepth.set(depth, []);
    byDepth.get(depth)!.push(n);
  }
  const depths = Array.from(byDepth.keys()).sort((a, b) => a - b);
  const positioned: PositionedNode[] = [];

  for (const depth of depths) {
    const lane = byDepth.get(depth)!.slice().sort((a, b) => (b.render?.importance ?? 0) - (a.render?.importance ?? 0));
    const laneHeight = (lane.length - 1) * nodeGapY;
    const startOffset = -laneHeight / 2;
    lane.forEach((n, i) => {
      const along = depth * nodeGapX;
      const cross = startOffset + i * nodeGapY;
      if (direction === "TB") {
        positioned.push({ id: n.id, x: cross, y: along });
      } else {
        // LR (default): depth grows left -> right, siblings stack top -> bottom
        positioned.push({ id: n.id, x: along, y: cross });
      }
    });
  }
  return positioned;
}
