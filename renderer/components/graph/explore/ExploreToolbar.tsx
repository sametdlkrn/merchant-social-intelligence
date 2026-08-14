"use client";

import { useState, type ReactNode } from "react";
import type { ExploreCluster } from "@/lib/contract/exploreTypes";
import type { EdgeDensityFilter, ImportanceFilter } from "@/lib/explore/filters";
import type { PathResult } from "@/lib/explore/pathfinder";
import type { StoryPlaybackState } from "@/lib/story/useStoryPlayback";
import type { SemanticGroup } from "@/lib/contract/types";
import { semanticGroupTokens } from "@/lib/theme/tokens";

const FILTERABLE_GROUPS: SemanticGroup[] = ["STRENGTH", "WEAKNESS", "RISK", "PATTERN", "OPPORTUNITY", "RECOMMENDATION", "EVIDENCE"];

export interface ExploreToolbarProps {
  clusters: ExploreCluster[];
  collapsedClusters: Set<string>;
  onToggleCluster: (id: string) => void;

  edgeDensity: EdgeDensityFilter;
  onEdgeDensityChange: (v: EdgeDensityFilter) => void;

  importanceFilter: ImportanceFilter;
  onImportanceFilterChange: (v: ImportanceFilter) => void;

  activeGroups: Set<SemanticGroup>;
  onToggleGroup: (g: SemanticGroup) => void;

  sources: string[];
  activeSources: Set<string>;
  onToggleSource: (s: string) => void;

  searchQuery: string;
  onSearchChange: (v: string) => void;
  searchMatchCount: number;
  onFocusFirstMatch: () => void;

  focusedNodeId: string | null;
  focusHops: 1 | 2 | 3;
  onFocusHopsChange: (hops: 1 | 2 | 3) => void;
  onClearFocus: () => void;

  pathFrom: string | null;
  pathTo: string | null;
  pathResult: PathResult | null;
  onPickPathFrom: () => void;
  onPickPathTo: () => void;
  onFindConnection: () => void;
  onClearPath: () => void;

  hasStoryRef: boolean;
  showStoryOverlay: boolean;
  onToggleStoryOverlay: () => void;
  playback: StoryPlaybackState;

  showMinimap: boolean;
  onToggleMinimap: () => void;
  debugMode: boolean;
  onToggleDebugMode: () => void;
  onFit: () => void;
}

const chip = "px-2 py-1 rounded text-[10.5px] border transition-colors";
const chipOff = "border-border text-textSecondary hover:text-textPrimary hover:border-borderStrong";
const chipOn = "border-accent/50 bg-accent/10 text-accent";
const btnBase =
  "px-2.5 py-1.5 text-[11px] font-medium rounded-md border border-border text-textSecondary hover:text-textPrimary hover:border-borderStrong transition-colors disabled:opacity-30 disabled:pointer-events-none";

/**
 * Explore toolbar (spec section 49 — kept to the listed minimum set:
 * Story/Explore toggle lives one level up in `GraphWorkspace`; here it's
 * search, fit, filters, clusters, edge density, plus focus/path/story
 * overlay controls grouped behind small collapsible panels so the default
 * view doesn't turn into a dashboard).
 */
export function ExploreToolbar(props: ExploreToolbarProps) {
  const [openPanel, setOpenPanel] = useState<"filters" | "clusters" | "focus" | null>(null);
  const toggle = (panel: "filters" | "clusters" | "focus") => setOpenPanel((p) => (p === panel ? null : panel));

  return (
    <div className="pointer-events-auto absolute inset-x-3 top-3 flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <div className="flex items-center gap-1 rounded-md border border-border bg-surface/90 px-2 py-1">
          <input
            value={props.searchQuery}
            onChange={(e) => props.onSearchChange(e.target.value)}
            placeholder="Search node, domain, pattern…"
            aria-label="Search graph"
            className="bg-transparent text-[11px] text-textPrimary placeholder:text-textMuted outline-none w-48"
          />
          {props.searchQuery ? (
            <button onClick={props.onFocusFirstMatch} className={`${chip} ${chipOff}`} disabled={props.searchMatchCount === 0}>
              {props.searchMatchCount} match{props.searchMatchCount === 1 ? "" : "es"}
            </button>
          ) : null}
        </div>

        <button className={btnBase} onClick={props.onFit}>
          Fit
        </button>

        <button className={btnBase} aria-pressed={openPanel === "filters"} onClick={() => toggle("filters")}>
          Filters
        </button>
        <button className={btnBase} aria-pressed={openPanel === "clusters"} onClick={() => toggle("clusters")}>
          Clusters ({props.clusters.length})
        </button>
        <button className={btnBase} aria-pressed={openPanel === "focus"} onClick={() => toggle("focus")}>
          Focus / Path
        </button>

        <div className="flex items-center gap-1 rounded-md border border-border bg-surface/90 p-1">
          {(["ALL", "IMPORTANT", "STORY_RELEVANT"] as const).map((level) => (
            <button
              key={level}
              onClick={() => props.onEdgeDensityChange(level)}
              className={`${chip} ${props.edgeDensity === level ? chipOn : chipOff}`}
            >
              {level}
            </button>
          ))}
        </div>

        {props.hasStoryRef ? (
          <button
            className={`${btnBase} ${props.showStoryOverlay ? "border-accent/50 text-accent bg-accent/10" : ""}`}
            onClick={props.onToggleStoryOverlay}
          >
            {props.showStoryOverlay ? "Hide Story Path" : "Show Story Path"}
          </button>
        ) : null}

        <button className={btnBase} onClick={props.onToggleMinimap} aria-pressed={props.showMinimap}>
          Minimap
        </button>
        {process.env.NODE_ENV !== "production" ? (
          <button className={btnBase} onClick={props.onToggleDebugMode} aria-pressed={props.debugMode}>
            {props.debugMode ? "Debug: On" : "Debug: Off"}
          </button>
        ) : null}
        <button className={`${btnBase} opacity-40 cursor-not-allowed`} disabled title="Timeline — architecture placeholder, not wired up yet">
          Time
        </button>
      </div>

      {props.showStoryOverlay ? (
        <div className="flex items-center gap-1 rounded-md border border-border bg-surface/90 p-1 self-start">
          <button className={btnBase} onClick={props.playback.previous} disabled={props.playback.beatIndex <= -1}>
            ◀
          </button>
          {props.playback.isPlaying ? (
            <button className={btnBase} onClick={props.playback.pause}>
              Pause
            </button>
          ) : (
            <button className={btnBase} onClick={props.playback.play} disabled={props.playback.totalBeats === 0}>
              Play
            </button>
          )}
          <button className={btnBase} onClick={props.playback.next} disabled={props.playback.beatIndex >= props.playback.totalBeats - 1}>
            ▶
          </button>
          <button className={btnBase} onClick={props.playback.restart}>
            Restart
          </button>
          {props.playback.totalBeats > 0 ? (
            <span className="px-1 text-[10px] text-textMuted font-mono">
              {Math.max(props.playback.beatIndex + 1, 0)}/{props.playback.totalBeats}
            </span>
          ) : null}
        </div>
      ) : null}

      {openPanel === "filters" ? (
        <Panel>
          <div className="text-[9.5px] uppercase tracking-wide text-textMuted mb-1">Importance</div>
          <div className="flex flex-wrap gap-1 mb-2">
            {(["all", "top25", "top10", "critical"] as ImportanceFilter[]).map((f) => (
              <button key={f} onClick={() => props.onImportanceFilterChange(f)} className={`${chip} ${props.importanceFilter === f ? chipOn : chipOff}`}>
                {f === "all" ? "All nodes" : f === "top25" ? "Top 25%" : f === "top10" ? "Top 10%" : "Critical only"}
              </button>
            ))}
          </div>
          <div className="text-[9.5px] uppercase tracking-wide text-textMuted mb-1">Semantic type</div>
          <div className="flex flex-wrap gap-1 mb-2">
            {FILTERABLE_GROUPS.map((g) => (
              <button
                key={g}
                onClick={() => props.onToggleGroup(g)}
                className={`${chip} ${props.activeGroups.has(g) ? chipOn : chipOff}`}
                style={props.activeGroups.has(g) ? { borderColor: semanticGroupTokens[g].accent, color: semanticGroupTokens[g].accent } : undefined}
              >
                {semanticGroupTokens[g].label}
              </button>
            ))}
          </div>
          {process.env.NODE_ENV !== "production" && props.sources.length > 0 ? (
            <>
              <div className="text-[9.5px] uppercase tracking-wide text-textMuted mb-1">Source (dev)</div>
              <div className="flex flex-wrap gap-1">
                {props.sources.map((s) => (
                  <button key={s} onClick={() => props.onToggleSource(s)} className={`${chip} ${props.activeSources.has(s) ? chipOn : chipOff}`}>
                    {s}
                  </button>
                ))}
              </div>
            </>
          ) : null}
        </Panel>
      ) : null}

      {openPanel === "clusters" ? (
        <Panel>
          <div className="max-h-48 overflow-y-auto space-y-1">
            {props.clusters.map((c) => (
              <div key={c.id} className="flex items-center justify-between gap-2 text-[11px]">
                <span className="text-textSecondary">
                  {c.label} <span className="text-textMuted">· {c.node_ids.length}</span>
                </span>
                <button onClick={() => props.onToggleCluster(c.id)} className={`${chip} ${props.collapsedClusters.has(c.id) ? chipOn : chipOff}`}>
                  {props.collapsedClusters.has(c.id) ? "Expand" : "Collapse"}
                </button>
              </div>
            ))}
          </div>
        </Panel>
      ) : null}

      {openPanel === "focus" ? (
        <Panel>
          <div className="text-[9.5px] uppercase tracking-wide text-textMuted mb-1">Neighborhood focus</div>
          <div className="flex items-center gap-2 mb-2">
            <span className="text-[11px] text-textSecondary">{props.focusedNodeId ? `Focused: ${props.focusedNodeId}` : "No node focused — select one, then set hop depth"}</span>
          </div>
          <div className="flex items-center gap-1 mb-2">
            {[1, 2, 3].map((h) => (
              <button key={h} onClick={() => props.onFocusHopsChange(h as 1 | 2 | 3)} className={`${chip} ${props.focusHops === h ? chipOn : chipOff}`}>
                {h}-hop
              </button>
            ))}
            <button onClick={props.onClearFocus} className={`${chip} ${chipOff}`} disabled={!props.focusedNodeId}>
              Clear
            </button>
          </div>
          <div className="text-[9.5px] uppercase tracking-wide text-textMuted mb-1 pt-2 border-t border-border">Find Connection</div>
          <div className="flex items-center gap-1 flex-wrap">
            <span className="text-[10.5px] text-textMuted">from: {props.pathFrom ?? "—"}</span>
            <span className="text-[10.5px] text-textMuted">to: {props.pathTo ?? "—"}</span>
            <button onClick={props.onFindConnection} className={`${chip} ${chipOff}`} disabled={!props.pathFrom || !props.pathTo}>
              Find Connection
            </button>
            <button onClick={props.onClearPath} className={`${chip} ${chipOff}`} disabled={!props.pathFrom && !props.pathTo}>
              Clear
            </button>
          </div>
          {props.pathResult ? (
            <div className="mt-1.5 text-[10.5px] text-accent font-mono">{props.pathResult.nodeIds.join(" → ")}</div>
          ) : props.pathFrom && props.pathTo ? (
            <div className="mt-1.5 text-[10.5px] text-textMuted">no path found between these two nodes</div>
          ) : null}
        </Panel>
      ) : null}
    </div>
  );
}

function Panel({ children }: { children: ReactNode }) {
  return <div className="w-full max-w-md rounded-md border border-border bg-surface/95 backdrop-blur p-2.5">{children}</div>;
}
