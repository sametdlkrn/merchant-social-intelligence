"use client";

import type { GraphNode } from "@/lib/contract/types";
import { semanticGroupTokens } from "@/lib/theme/tokens";

export interface NodeDetailPanelProps {
  node: GraphNode | null;
  onClose: () => void;
}

/**
 * Explore/debug-oriented detail panel (spec section 27). Purely a reading
 * surface over fields already in the contract — never shown in the social
 * export, never mutates anything.
 */
export function NodeDetailPanel({ node, onClose }: NodeDetailPanelProps) {
  if (!node) return null;
  const token = node.render ? semanticGroupTokens[node.render.group] : null;

  return (
    <aside className="absolute right-3 top-3 w-72 rounded-lg border border-border bg-surfaceElevated/95 backdrop-blur p-4 shadow-2xl">
      <div className="flex items-start justify-between gap-2">
        <div>
          {token ? (
            <div className="text-[10px] font-bold uppercase tracking-widest mb-1" style={{ color: token.accent }}>
              {token.label}
            </div>
          ) : null}
          <div className="text-sm font-semibold text-textPrimary leading-snug">{node.label}</div>
        </div>
        <button onClick={onClose} aria-label="Close node detail" className="text-textMuted hover:text-textPrimary text-sm leading-none">
          ✕
        </button>
      </div>

      <dl className="mt-3 space-y-1.5 text-[11px]">
        <Row label="semantic type" value={node.semantic_type} />
        <Row label="source" value={node.source} />
        <Row label="confidence" value={node.confidence.toFixed(2)} />
        <Row label="derived" value={node.derived ? "true" : "false"} />
        {node.derived_from.length > 0 ? <Row label="derived from" value={node.derived_from.join(", ")} /> : null}
        {node.evidence_refs.length > 0 ? (
          <div>
            <dt className="text-textMuted">evidence refs</dt>
            <dd className="mt-0.5 space-y-0.5 font-mono text-[10px] text-textSecondary">
              {node.evidence_refs.map((ref) => (
                <div key={ref}>{ref}</div>
              ))}
            </dd>
          </div>
        ) : null}
      </dl>
    </aside>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-2">
      <dt className="text-textMuted">{label}</dt>
      <dd className="text-textSecondary font-mono">{value}</dd>
    </div>
  );
}
