import type { GraphCluster, GraphNode, LayoutHint } from "@/lib/contract/types";
import { layeredLayout, type PositionedNode } from "./layeredLayout";
import { radialLayout } from "./radialLayout";
import { clusteredLayout } from "./clusteredLayout";

export type { PositionedNode } from "./layeredLayout";

/**
 * Dispatches to the layout engine named by `layout_hint.mode`. The
 * backend hint is advisory data, not a coordinate — this module is where
 * that hint becomes actual x/y numbers. Unknown modes fall back to the
 * layered engine (spec section 12: "layered/LR is what V6 MVP should run
 * best").
 */
export function computeLayout(nodes: GraphNode[], clusters: GraphCluster[], hint: LayoutHint): PositionedNode[] {
  switch (hint.mode) {
    case "radial":
      return radialLayout(nodes, hint.density);
    case "clustered":
      return clusteredLayout(nodes, clusters, hint.density);
    case "layered":
    default:
      return layeredLayout(nodes, hint.density, hint.direction);
  }
}
