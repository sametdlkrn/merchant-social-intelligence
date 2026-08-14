import type { GraphNode } from "@/lib/contract/types";
import type { PositionedNode } from "./layeredLayout";
import { densityFor } from "@/lib/theme/tokens";

/**
 * Radial layout (spec section 14): used when one insight/derived node is
 * supported by several evidence nodes. The highest-importance node is
 * placed at the center; the rest are spread evenly around it. Radius is
 * derived from density + node count so cards never overlap.
 */
export function radialLayout(nodes: GraphNode[], density: string): PositionedNode[] {
  if (nodes.length === 0) return [];
  const { nodeGapX } = densityFor(density);
  const sorted = nodes.slice().sort((a, b) => (b.render?.importance ?? 0) - (a.render?.importance ?? 0));
  const center = sorted[0];
  const rest = sorted.slice(1);

  const radius = Math.max(220, nodeGapX * 0.9 + rest.length * 18);
  const positioned: PositionedNode[] = [{ id: center.id, x: 0, y: 0 }];

  const angleStep = rest.length > 0 ? (2 * Math.PI) / rest.length : 0;
  rest.forEach((n, i) => {
    // Start at -90deg (top) so the arrangement reads top-down, not
    // starting mid-right, for a calmer default composition.
    const angle = -Math.PI / 2 + i * angleStep;
    positioned.push({
      id: n.id,
      x: Math.cos(angle) * radius,
      y: Math.sin(angle) * radius,
    });
  });
  return positioned;
}
