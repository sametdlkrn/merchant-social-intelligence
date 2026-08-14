"use client";

import type { ReactFlowInstance } from "reactflow";
import type { StoryPlaybackState } from "@/lib/story/useStoryPlayback";

export interface GraphControlsProps {
  instance: ReactFlowInstance | null;
  storyPathNodeIds: string[];
  playback: StoryPlaybackState;
  density: string;
  debugMode: boolean;
  onToggleDebugMode: () => void;
}

const btnBase =
  "px-2.5 py-1.5 text-[11px] font-medium rounded-md border border-border text-textSecondary hover:text-textPrimary hover:border-borderStrong transition-colors disabled:opacity-30 disabled:pointer-events-none";

/**
 * Minimal control rail (spec sections 23, 30-31, 33, 56). Zoom/pan/fitView
 * are React Flow built-ins; this adds only what the spec explicitly asks
 * for on top: Fit Story, playback transport, density readout, debug
 * toggle. No MiniMap, no extra chrome.
 */
export function GraphControls({ instance, storyPathNodeIds, playback, density, debugMode, onToggleDebugMode }: GraphControlsProps) {
  const fitAll = () => instance?.fitView({ padding: 0.2, duration: 400 });
  const fitStory = () => {
    if (!instance || storyPathNodeIds.length === 0) return;
    instance.fitView({ nodes: storyPathNodeIds.map((id) => ({ id })), padding: 0.35, duration: 400 });
  };

  return (
    <div className="flex flex-wrap items-center gap-2">
      <div className="flex items-center gap-1 rounded-md border border-border bg-surface/80 p-1">
        <button className={btnBase} onClick={() => instance?.zoomOut({ duration: 200 })} aria-label="Zoom out">
          −
        </button>
        <button className={btnBase} onClick={() => instance?.zoomIn({ duration: 200 })} aria-label="Zoom in">
          +
        </button>
        <button className={btnBase} onClick={fitAll} aria-label="Fit all nodes">
          Fit All
        </button>
        <button className={btnBase} onClick={fitStory} disabled={storyPathNodeIds.length === 0} aria-label="Fit story path">
          Fit Story
        </button>
      </div>

      <div className="flex items-center gap-1 rounded-md border border-border bg-surface/80 p-1">
        <button className={btnBase} onClick={playback.previous} disabled={playback.beatIndex <= -1} aria-label="Previous beat">
          ◀
        </button>
        {playback.isPlaying ? (
          <button className={btnBase} onClick={playback.pause} aria-label="Pause story playback">
            Pause
          </button>
        ) : (
          <button className={btnBase} onClick={playback.play} disabled={playback.totalBeats === 0} aria-label="Play story playback">
            Play
          </button>
        )}
        <button className={btnBase} onClick={playback.next} disabled={playback.beatIndex >= playback.totalBeats - 1} aria-label="Next beat">
          ▶
        </button>
        <button className={btnBase} onClick={playback.restart} aria-label="Restart story playback">
          Restart
        </button>
        {playback.totalBeats > 0 ? (
          <span className="px-1 text-[10px] text-textMuted font-mono">
            {Math.max(playback.beatIndex + 1, 0)}/{playback.totalBeats}
          </span>
        ) : null}
      </div>

      <div className="flex items-center gap-1 rounded-md border border-border bg-surface/80 px-2.5 py-1.5 text-[10px] text-textMuted font-mono uppercase tracking-wide">
        density: {density}
      </div>

      {process.env.NODE_ENV !== "production" ? (
        <button className={btnBase} onClick={onToggleDebugMode} aria-pressed={debugMode}>
          {debugMode ? "Debug: On" : "Debug: Off"}
        </button>
      ) : null}
    </div>
  );
}
