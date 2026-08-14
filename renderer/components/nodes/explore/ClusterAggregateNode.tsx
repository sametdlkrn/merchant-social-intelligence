"use client";

import { Handle, Position, type NodeProps } from "reactflow";
import type { ExploreFlowNodeData } from "@/lib/adapters/exploreContractToFlow";
import { canvasTokens } from "@/lib/theme/tokens";

/**
 * Collapsed-cluster aggregate node (spec sections 13-14). Visually
 * distinct (dashed border, muted fill, "· N" count) so it never reads as
 * a real intelligence claim — clicking it expands the cluster rather than
 * opening a node detail panel.
 */
export default function ClusterAggregateNode({ data, selected }: NodeProps<ExploreFlowNodeData>) {
  const { node } = data;
  if (data.__hidden) return null;

  return (
    <div
      className="nodrag"
      style={{
        padding: "10px 16px",
        borderRadius: 10,
        background: "#161a22",
        border: `1.5px dashed ${selected ? canvasTokens.accent : canvasTokens.borderStrong}`,
        color: canvasTokens.textSecondary,
        fontSize: 11.5,
        fontWeight: 650,
        letterSpacing: "0.02em",
        opacity: data.__dimmed ? 0.25 : 1,
      }}
      title="Collapsed cluster — visual grouping only, not an intelligence claim"
    >
      <Handle type="target" position={Position.Left} style={{ opacity: 0 }} />
      {node.label}
      <div style={{ fontSize: 8.5, color: canvasTokens.textMuted, marginTop: 2, textTransform: "uppercase", letterSpacing: "0.06em" }}>
        visual only — click to expand
      </div>
      <Handle type="source" position={Position.Right} style={{ opacity: 0 }} />
    </div>
  );
}
