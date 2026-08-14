"use client";

import { BaseEdge, getBezierPath, type EdgeProps } from "reactflow";
import type { ExploreFlowEdgeData } from "@/lib/adapters/exploreContractToFlow";
import { canvasTokens, edgeStyleFor } from "@/lib/theme/tokens";

/**
 * Explore-mode edge. No animation by default (spec section 51 — animating
 * hundreds of edges is both a performance and a visual-noise problem);
 * animation/pulse is reserved for the selected path / story overlay,
 * layered on top via `__highlighted` (see ExploreGraph).
 */
export default function ExploreEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  markerEnd,
}: EdgeProps<ExploreFlowEdgeData>) {
  if (data?.__hidden) return null;
  const [edgePath] = getBezierPath({ sourceX, sourceY, sourcePosition, targetX, targetY, targetPosition });
  const relation = data?.edge.relation ?? "RELATED_TO";
  const style = edgeStyleFor(relation);
  const highlighted = data?.__highlighted === true;
  const dimmed = data?.__dimmed === true;

  return (
    <BaseEdge
      id={id}
      path={edgePath}
      markerEnd={markerEnd}
      style={{
        stroke: highlighted ? canvasTokens.edgeStoryPath : canvasTokens.edgeMuted,
        strokeWidth: highlighted ? style.strokeWidth + 0.6 : style.strokeWidth * 0.8,
        strokeDasharray: highlighted ? "5 4" : style.dashArray,
        opacity: dimmed ? 0.06 : highlighted ? 1 : 0.35,
        filter: highlighted ? "drop-shadow(0 0 3px rgba(95,185,255,0.4))" : undefined,
        animation: highlighted ? "mi-edge-flow 1.1s linear infinite" : undefined,
        transition: "opacity 250ms ease",
      }}
    />
  );
}
