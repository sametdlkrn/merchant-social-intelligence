"use client";

import type { CSSProperties } from "react";
import { Handle, Position, type NodeProps } from "reactflow";
import { motion } from "framer-motion";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";
import { importanceTier, importanceTierTokens, semanticGroupTokens } from "@/lib/theme/tokens";
import { useDebugMode } from "@/lib/story/debugMode";
import type { SemanticGroup } from "@/lib/contract/types";

interface BaseNodeProps extends NodeProps<FlowNodeData> {
  group: SemanticGroup;
}

/**
 * Shared "intelligence data card" shell (spec section 7-8). Every
 * semantic node type renders through this component so they read as one
 * design system rather than unrelated widgets — only the accent token,
 * eyebrow label, and value line differ per group.
 */
export function BaseNode({ data, group, selected }: BaseNodeProps) {
  const { node, onStoryPath } = data;
  const render = node.render;
  const importance = render?.importance ?? 40;
  const tier = importanceTier(importance);
  const tierTokens = importanceTierTokens[tier];
  const groupToken = semanticGroupTokens[group];
  const debug = useDebugMode();

  const isRevealed = data.__revealed !== false; // default true when playback isn't driving visibility
  const dimmedByStoryFocus = data.__dimmed === true;

  return (
    <motion.div
      initial={false}
      animate={{
        opacity: isRevealed ? (dimmedByStoryFocus ? 0.28 : tierTokens.opacity) : 0,
        scale: isRevealed ? tierTokens.scale : 0.85,
      }}
      transition={{ duration: 0.35, ease: "easeOut" }}
      className="nodrag"
      style={{ zIndex: tierTokens.zIndex }}
    >
      <Handle type="target" position={Position.Left} style={handleStyle} />
      <div
        role="group"
        aria-label={`${groupToken.label}: ${node.label}`}
        tabIndex={0}
        className="focus:outline-none focus-visible:ring-2 focus-visible:ring-accent rounded-lg"
        style={{
          minWidth: 168,
          maxWidth: 220,
          borderRadius: 10,
          padding: "9px 12px",
          background: selected ? groupToken.accentSoft : "#12151bcc",
          backdropFilter: "blur(2px)",
          border: `${tierTokens.borderWidth}px solid ${selected || onStoryPath ? groupToken.accent : groupToken.border}`,
          boxShadow: onStoryPath
            ? `0 0 0 1px ${groupToken.accent}55, 0 4px 16px -4px ${groupToken.accent}66`
            : "0 2px 8px -4px rgba(0,0,0,0.6)",
        }}
      >
        <div
          style={{
            fontSize: 9.5,
            letterSpacing: "0.08em",
            fontWeight: 700,
            color: groupToken.accent,
            textTransform: "uppercase",
            marginBottom: 3,
          }}
        >
          {groupToken.label}
        </div>
        <div
          style={{
            fontSize: 12.5,
            fontWeight: tierTokens.labelWeight,
            color: "#e7ebf3",
            lineHeight: 1.25,
          }}
        >
          {render?.compact_label ?? node.label}
        </div>
        {render?.value_label ? (
          <div style={{ fontSize: 10.5, color: "#8b93a5", marginTop: 3 }}>{render.value_label}</div>
        ) : node.confidence ? (
          <div style={{ fontSize: 10, color: "#5b6172", marginTop: 3, fontFamily: "ui-monospace, monospace" }}>
            confidence: {node.confidence.toFixed(2)}
          </div>
        ) : null}
        {debug ? (
          <div
            style={{
              marginTop: 5,
              paddingTop: 5,
              borderTop: "1px dashed #262b35",
              fontSize: 9,
              color: "#5b6172",
              fontFamily: "ui-monospace, monospace",
              lineHeight: 1.5,
            }}
          >
            <div>id: {node.id}</div>
            <div>depth: {render?.depth ?? "—"}</div>
            <div>importance: {render?.importance ?? "—"}</div>
            <div>semantic_type: {node.semantic_type}</div>
          </div>
        ) : null}
      </div>
      <Handle type="source" position={Position.Right} style={handleStyle} />
    </motion.div>
  );
}

const handleStyle: CSSProperties = {
  width: 6,
  height: 6,
  background: "#3a4150",
  border: "none",
};
