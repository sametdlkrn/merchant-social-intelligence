"use client";

import type { ReactNode } from "react";
import type { ExploreCluster, ExploreEdge, ExploreNode } from "@/lib/contract/exploreTypes";
import type { VisualDegree } from "@/lib/explore/metrics";
import { semanticGroupTokens } from "@/lib/theme/tokens";

export interface ExploreDetailDrawerProps {
  node: ExploreNode;
  cluster: ExploreCluster | null;
  degree: VisualDegree;
  incoming: ExploreEdge[];
  outgoing: ExploreEdge[];
  onClose: () => void;
  onPickPathFrom: () => void;
  onPickPathTo: () => void;
  viewAsStoryKey: string | null;
  onViewAsStory?: (fixtureKey: string) => void;
}

/**
 * Node Detail Drawer V2 (spec sections 35-36). Extends V6's single-panel
 * detail view with cluster membership, visual-graph-metric degree, and
 * incoming/outgoing edges kept in clearly separate lists so direction
 * stays legible even for a node with a dozen connections.
 */
export function ExploreDetailDrawer({
  node,
  cluster,
  degree,
  incoming,
  outgoing,
  onClose,
  onPickPathFrom,
  onPickPathTo,
  viewAsStoryKey,
  onViewAsStory,
}: ExploreDetailDrawerProps) {
  const token = node.render ? semanticGroupTokens[node.render.group] : null;

  return (
    <aside className="pointer-events-auto absolute right-3 top-3 w-80 max-h-[calc(100%-24px)] overflow-y-auto rounded-lg border border-border bg-surfaceElevated/95 backdrop-blur p-4 shadow-2xl">
      <div className="flex items-start justify-between gap-2">
        <div>
          {token ? (
            <div className="text-[10px] font-bold uppercase tracking-widest mb-1" style={{ color: token.accent }}>
              {token.label}
              {node.render?.visual_only ? " · visual only" : ""}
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
        <Row label="cluster" value={cluster?.label ?? "—"} />
        <Row label="importance" value={String(node.render?.importance ?? "—")} />
        {node.merchant ? <Row label="merchant" value={node.merchant} /> : null}
        <Row label="derived" value={node.derived ? "true" : "false"} />
      </dl>

      <div className="mt-3 pt-3 border-t border-border grid grid-cols-3 gap-1.5 text-[10px] font-mono text-textMuted">
        <MetricTile label="degree" value={degree.degree} note="visual graph metric" />
        <MetricTile label="in" value={degree.inDegree} note="visual graph metric" />
        <MetricTile label="out" value={degree.outDegree} note="visual graph metric" />
      </div>

      {node.evidence_refs.length > 0 ? (
        <Section title="evidence refs">
          {node.evidence_refs.map((ref) => (
            <div key={ref} className="font-mono text-[10px] text-textSecondary">
              {ref}
            </div>
          ))}
        </Section>
      ) : null}

      <Section title={`incoming (${incoming.length})`}>
        {incoming.length === 0 ? (
          <div className="text-textMuted text-[10.5px]">none</div>
        ) : (
          incoming.map((e) => (
            <div key={e.id} className="text-[10.5px] text-textSecondary">
              {e.from} <span className="text-textMuted">→ {e.relation} →</span>
            </div>
          ))
        )}
      </Section>

      <Section title={`outgoing (${outgoing.length})`}>
        {outgoing.length === 0 ? (
          <div className="text-textMuted text-[10.5px]">none</div>
        ) : (
          outgoing.map((e) => (
            <div key={e.id} className="text-[10.5px] text-textSecondary">
              <span className="text-textMuted">→ {e.relation} →</span> {e.to}
            </div>
          ))
        )}
      </Section>

      <div className="mt-3 pt-3 border-t border-border flex flex-wrap gap-1.5">
        <button onClick={onPickPathFrom} className="rounded border border-border px-2 py-1 text-[10.5px] text-textSecondary hover:text-textPrimary hover:border-borderStrong">
          Set as path start
        </button>
        <button onClick={onPickPathTo} className="rounded border border-border px-2 py-1 text-[10.5px] text-textSecondary hover:text-textPrimary hover:border-borderStrong">
          Set as path end
        </button>
        {viewAsStoryKey && onViewAsStory ? (
          <button
            onClick={() => onViewAsStory(viewAsStoryKey)}
            className="rounded border border-accent/50 bg-accent/10 px-2 py-1 text-[10.5px] text-accent hover:bg-accent/20"
          >
            View as Story
          </button>
        ) : null}
      </div>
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

function MetricTile({ label, value, note }: { label: string; value: number; note: string }) {
  return (
    <div className="rounded border border-border px-1.5 py-1 text-center" title={note}>
      <div className="text-textPrimary text-[12px]">{value}</div>
      <div className="text-textMuted text-[8.5px] uppercase tracking-wide">{label}</div>
    </div>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="mt-3 pt-3 border-t border-border">
      <div className="text-textMuted text-[9.5px] uppercase tracking-wide mb-1">{title}</div>
      <div className="space-y-0.5 max-h-24 overflow-y-auto">{children}</div>
    </div>
  );
}
