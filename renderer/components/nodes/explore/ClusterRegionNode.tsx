"use client";

import type { NodeProps } from "reactflow";
import { canvasTokens } from "@/lib/theme/tokens";

export interface ClusterRegionData {
  label: string;
  count: number;
  width: number;
  height: number;
  collapsed: boolean;
  visible: boolean;
}

/**
 * Cluster background region (spec section 12) — "PRODUCT", "TRUST", etc.
 * rendered as a soft-bordered backdrop behind their member nodes, with a
 * label and node-density count. Non-interactive itself (clicks pass
 * through to member nodes); collapse/expand is triggered from the
 * cluster list in the toolbar, not by clicking the region.
 */
export default function ClusterRegionNode({ data }: NodeProps<ClusterRegionData>) {
  if (!data.visible) return null;
  return (
    <div
      style={{
        width: data.width,
        height: data.height,
        borderRadius: 22,
        border: `1px solid ${canvasTokens.border}`,
        background: "linear-gradient(180deg, rgba(95,185,255,0.035), rgba(95,185,255,0.01))",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          position: "absolute",
          top: 10,
          left: 14,
          fontSize: 10.5,
          fontWeight: 700,
          letterSpacing: "0.08em",
          textTransform: "uppercase",
          color: canvasTokens.textMuted,
        }}
      >
        {data.label} <span style={{ color: canvasTokens.textMuted, opacity: 0.7 }}>· {data.count} nodes</span>
      </div>
    </div>
  );
}
