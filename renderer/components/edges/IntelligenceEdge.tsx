"use client";

import { BaseEdge, EdgeLabelRenderer, getBezierPath, type EdgeProps } from "reactflow";
import type { FlowEdgeData } from "@/lib/adapters/rendererContractToFlow";
import { canvasTokens, edgeStyleFor } from "@/lib/theme/tokens";

/**
 * Default (non-story-path) edge. Direction is drawn exactly as React Flow
 * receives it from the adapter — source is always the contract's `from`,
 * target is always `to` (spec section 16). Relation type changes line
 * weight/dash, never just color, so meaning survives without color vision
 * (spec section 18/50).
 */
export default function IntelligenceEdge({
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
  const relation = data?.edge.relation ?? "RELATED_TO";
  const style = edgeStyleFor(relation);
  const revealed = data?.__revealed !== false;
  const dimmed = data?.__dimmed === true;

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        markerEnd={markerEnd}
        style={{
          stroke: canvasTokens.edgeDefault,
          strokeWidth: style.strokeWidth,
          strokeDasharray: style.dashArray,
          opacity: revealed ? (dimmed ? 0.12 : 0.55) : 0,
          transition: "opacity 300ms ease",
        }}
      />
      {style.label && revealed && !dimmed ? (
        <EdgeLabelRenderer>
          <div
            style={{
              position: "absolute",
              transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
              fontSize: 8.5,
              padding: "1px 5px",
              borderRadius: 4,
              background: "#12151bdd",
              border: `1px solid ${canvasTokens.border}`,
              color: canvasTokens.textSecondary,
              letterSpacing: "0.03em",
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
