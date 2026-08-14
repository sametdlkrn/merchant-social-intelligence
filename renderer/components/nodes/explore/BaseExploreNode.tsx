"use client";

import { Handle, Position, type NodeProps } from "reactflow";
import type { ExploreFlowNodeData } from "@/lib/adapters/exploreContractToFlow";
import { semanticGroupTokens, importanceTier, importanceTierTokens } from "@/lib/theme/tokens";
import { useZoomLevel } from "@/lib/explore/zoomLevelContext";
import { displayRulesForLevel } from "@/lib/explore/semanticZoom";
import { useDebugMode } from "@/lib/story/debugMode";
import type { SemanticGroup } from "@/lib/contract/types";

interface BaseExploreNodeProps extends NodeProps<ExploreFlowNodeData> {
  group: SemanticGroup;
}

/**
 * Shared Explore-mode card shell — a denser sibling of V6's `BaseNode`,
 * built for hundreds of instances on screen at once. Detail level reacts
 * to `useZoomLevel()` (progressive disclosure, spec section 8) rather
 * than always rendering the full card, which is what keeps a 200+ node
 * canvas from becoming an unreadable wall of text at overview zoom.
 */
export function BaseExploreNode({ data, group, selected }: BaseExploreNodeProps) {
  const { node } = data;
  const zoomLevel = useZoomLevel();
  const rules = displayRulesForLevel(zoomLevel);
  const debug = useDebugMode();
  const groupToken = semanticGroupTokens[group];
  const importance = node.render?.importance ?? 40;
  const tier = importanceTier(importance);
  const tierTokens = importanceTierTokens[tier];

  const hidden = data.__hidden === true;
  const dimmed = data.__dimmed === true;
  const highlighted = data.__highlighted === true;

  if (hidden) return null;

  if (!rules.showIndividualNodes) {
    // OVERVIEW level: individual nodes fold away entirely — only cluster
    // regions render (see ClusterRegionNode); this component still mounts
    // (React Flow needs a position) but renders nothing visible.
    return <div style={{ width: 1, height: 1, opacity: 0 }} />;
  }

  const opacity = dimmed ? 0.16 : tierTokens.opacity;

  if (!rules.showFullCard) {
    // CLUSTER/NODE level: compact chip — label only, no confidence/value.
    return (
      <div
        tabIndex={0}
        role="group"
        aria-label={`${groupToken.label}: ${node.label}`}
        className="focus:outline-none focus-visible:ring-2 focus-visible:ring-accent rounded-md nodrag"
        style={{
          opacity,
          padding: "4px 8px",
          borderRadius: 7,
          fontSize: 10,
          fontWeight: tierTokens.labelWeight,
          color: "#e7ebf3",
          background: "#12151bcc",
          border: `1px solid ${selected || highlighted ? groupToken.accent : groupToken.border}`,
          whiteSpace: "nowrap",
          boxShadow: highlighted ? `0 0 0 1px ${groupToken.accent}66, 0 0 10px -2px ${groupToken.accent}88` : undefined,
        }}
      >
        <Handle type="target" position={Position.Left} style={miniHandle} />
        {rules.showLabels ? (node.render?.compact_label ?? node.label) : ""}
        <Handle type="source" position={Position.Right} style={miniHandle} />
      </div>
    );
  }

  // DETAIL level: full card, same visual language as V6's BaseNode.
  return (
    <div
      tabIndex={0}
      role="group"
      aria-label={`${groupToken.label}: ${node.label}`}
      className="focus:outline-none focus-visible:ring-2 focus-visible:ring-accent rounded-lg nodrag"
      style={{
        opacity,
        minWidth: 160,
        maxWidth: 210,
        borderRadius: 9,
        padding: "8px 11px",
        background: selected ? groupToken.accentSoft : "#12151bdd",
        border: `${tierTokens.borderWidth}px solid ${selected || highlighted ? groupToken.accent : groupToken.border}`,
        boxShadow: highlighted ? `0 0 0 1px ${groupToken.accent}55, 0 4px 14px -4px ${groupToken.accent}66` : "0 2px 6px -3px rgba(0,0,0,0.5)",
      }}
    >
      <Handle type="target" position={Position.Left} style={miniHandle} />
      <div style={{ fontSize: 9, fontWeight: 700, letterSpacing: "0.07em", color: groupToken.accent, textTransform: "uppercase", marginBottom: 2 }}>
        {groupToken.label}
      </div>
      <div style={{ fontSize: 11.5, fontWeight: tierTokens.labelWeight, color: "#e7ebf3", lineHeight: 1.2 }}>
        {node.render?.compact_label ?? node.label}
      </div>
      {node.render?.value_label ? (
        <div style={{ fontSize: 9.5, color: "#8b93a5", marginTop: 2 }}>{node.render.value_label}</div>
      ) : (
        <div style={{ fontSize: 9, color: "#5b6172", marginTop: 2, fontFamily: "ui-monospace, monospace" }}>conf {node.confidence.toFixed(2)}</div>
      )}
      {debug ? (
        <div style={{ marginTop: 4, paddingTop: 4, borderTop: "1px dashed #262b35", fontSize: 8.5, color: "#5b6172", fontFamily: "ui-monospace, monospace" }}>
          <div>id: {node.id}</div>
          <div>cluster: {node.cluster_id ?? "—"}</div>
          {node.merchant ? <div>merchant: {node.merchant}</div> : null}
        </div>
      ) : null}
      <Handle type="source" position={Position.Right} style={miniHandle} />
    </div>
  );
}

const miniHandle = { width: 5, height: 5, background: "#3a4150", border: "none" };
