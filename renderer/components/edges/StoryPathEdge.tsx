"use client";

import { BaseEdge, EdgeLabelRenderer, getBezierPath, type EdgeProps } from "reactflow";
import type { FlowEdgeData } from "@/lib/adapters/rendererContractToFlow";
import { canvasTokens, edgeStyleFor } from "@/lib/theme/tokens";

/**
 * Story-path edge (spec section 19): higher opacity, an accent stroke,
 * and an animated dash so the main narrative thread reads clearly inside
 * a dense graph, without the frontend altering direction, relation, or
 * meaning — only emphasis.
 */
export default function StoryPathEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  markerEnd,
}: EdgeProps<FlowEdgeData>) {
  const [edgePath, labelX, labelY] = getBezierPath({ sourceX, sourceY, sourcePosition, targetX, targetY, targetPosition });
  const relation = data?.edge.relation ?? "SUPPORTS";
  const style = edgeStyleFor(relation);
  const revealed = data?.__revealed !== false;
  const animated = data?.edge.render?.animated ?? true;

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        markerEnd={markerEnd}
        style={{
          stroke: canvasTokens.edgeStoryPath,
          strokeWidth: style.strokeWidth + 0.8,
          strokeDasharray: animated ? "5 4" : style.dashArray,
          strokeDashoffset: 0,
          opacity: revealed ? 1 : 0,
          filter: revealed ? "drop-shadow(0 0 3px rgba(95,185,255,0.45))" : "none",
          transition: "opacity 350ms ease",
          animation: animated && revealed ? "mi-edge-flow 1.1s linear infinite" : undefined,
        }}
      />
      {revealed ? (
        <EdgeLabelRenderer>
          <div
            style={{
              position: "absolute",
              transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
              fontSize: 8.5,
              fontWeight: 700,
              padding: "1px 6px",
              borderRadius: 4,
              background: "#0d3a5c",
              border: `1px solid ${canvasTokens.edgeStoryPath}`,
              color: "#bfe3ff",
              letterSpacing: "0.04em",
              pointerEvents: "none",
            }}
            className="nodrag nopan"
          >
            {relation}
          </div>
        </EdgeLabelRenderer>
      ) : null}
    </>
  );
}
