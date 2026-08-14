"use client";

/** Development-only performance instrumentation (spec section 42). */
export interface PerformancePanelProps {
  nodeCount: number;
  edgeCount: number;
  clusterCount: number;
  visibleNodeCount: number;
  visibleEdgeCount: number;
  layoutMs: number;
  adaptMs: number;
}

export function PerformancePanel(props: PerformancePanelProps) {
  if (process.env.NODE_ENV === "production") return null;
  return (
    <div className="absolute left-3 bottom-3 rounded-md border border-border bg-surface/90 px-2.5 py-2 text-[10.5px] font-mono text-textSecondary space-y-0.5 pointer-events-auto">
      <div className="text-textMuted uppercase tracking-wide text-[9px] mb-1">visual graph metrics (dev)</div>
      <Row label="nodes" value={`${props.visibleNodeCount} / ${props.nodeCount}`} />
      <Row label="edges" value={`${props.visibleEdgeCount} / ${props.edgeCount}`} />
      <Row label="clusters" value={String(props.clusterCount)} />
      <Row label="layout" value={`${props.layoutMs}ms`} />
      <Row label="adapt" value={`${props.adaptMs}ms`} />
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <span className="text-textMuted">{label}</span>
      <span>{value}</span>
    </div>
  );
}
