"use client";

import { useMemo, useState } from "react";
import type { MotionContract } from "@/lib/motion/MotionContract";
import type { MotionPreviewHandle } from "./MotionPreview";
import { canvasTokens } from "@/lib/theme/tokens";

export interface TimelineControlsProps {
  motion: MotionContract;
  previewRef: React.RefObject<MotionPreviewHandle>;
  tMs: number;
  onScrub: (tMs: number) => void;
  playing: boolean;
  onPlayPause: () => void;
  speed: number;
  onSpeedChange: (speed: number) => void;
  showDebugger?: boolean;
}

const SPEEDS = [0.5, 1, 1.5, 2];

/**
 * Playback Controls V2 (spec sections 44-46, 89-90): Play/Pause/Restart/
 * Scrub/Next-Beat/Previous-Beat + a dev-only playback-speed selector and
 * a read-only timeline strip (`| intro | evidence | edge | insight | ... |`).
 * Export always renders the real 1x timeline regardless of this speed
 * control — it only affects the live RAF preview.
 */
export function TimelineControls({ motion, previewRef, tMs, onScrub, playing, onPlayPause, speed, onSpeedChange, showDebugger = false }: TimelineControlsProps) {
  const [debuggerOpen, setDebuggerOpen] = useState(false);

  const beatBoundaries = useMemo(() => motion.timeline.filter((e) => e.source_beat_order !== null).map((e) => e.start_ms).sort((a, b) => a - b), [motion.timeline]);

  const nextBeat = () => {
    const next = beatBoundaries.find((b) => b > tMs + 1);
    previewRef.current?.seek(next ?? motion.duration_ms);
    onScrub(next ?? motion.duration_ms);
  };
  const prevBeat = () => {
    const prev = [...beatBoundaries].reverse().find((b) => b < tMs - 1);
    previewRef.current?.seek(prev ?? 0);
    onScrub(prev ?? 0);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: 12, color: canvasTokens.textSecondary }}>
      <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
        <button onClick={() => { previewRef.current?.restart(); onScrub(0); }} style={btnStyle}>Restart</button>
        <button onClick={prevBeat} style={btnStyle}>◀ Beat</button>
        <button onClick={onPlayPause} style={btnStyle}>{playing ? "Pause" : "Play"}</button>
        <button onClick={nextBeat} style={btnStyle}>Beat ▶</button>
        <input
          type="range"
          min={0}
          max={motion.duration_ms}
          value={Math.round(tMs)}
          onChange={(e) => {
            const v = Number(e.target.value);
            previewRef.current?.seek(v);
            onScrub(v);
          }}
          style={{ flex: 1, minWidth: 120 }}
          aria-label="Timeline scrub"
        />
        <span>{Math.round(tMs)}ms</span>
        <select value={speed} onChange={(e) => onSpeedChange(Number(e.target.value))} aria-label="Playback speed (dev only)">
          {SPEEDS.map((s) => (
            <option key={s} value={s}>{s}x</option>
          ))}
        </select>
      </div>

      {/* Read-only timeline strip (spec section 44) */}
      <div style={{ display: "flex", width: "100%", height: 18, borderRadius: 4, overflow: "hidden", border: `1px solid ${canvasTokens.border}` }}>
        {motion.timeline.map((event, i) => (
          <div
            key={i}
            title={`${event.type} (${event.start_ms}-${event.end_ms}ms)`}
            style={{
              width: `${((event.end_ms - event.start_ms) / motion.duration_ms) * 100}%`,
              background: tMs >= event.start_ms && tMs < event.end_ms ? canvasTokens.accent : canvasTokens.surfaceElevated,
              borderRight: `1px solid ${canvasTokens.border}`,
            }}
          />
        ))}
      </div>

      {showDebugger && (
        <div>
          <button onClick={() => setDebuggerOpen((v) => !v)} style={btnStyle}>
            {debuggerOpen ? "Hide" : "Show"} Motion Contract Debugger
          </button>
          {debuggerOpen && (
            <pre
              style={{
                marginTop: 6,
                maxHeight: 220,
                overflow: "auto",
                background: canvasTokens.surface,
                border: `1px solid ${canvasTokens.border}`,
                borderRadius: 6,
                padding: 8,
                fontSize: 10,
              }}
            >
{JSON.stringify(
  {
    duration_ms: motion.duration_ms,
    safe_zone: motion.safe_zone,
    camera_plan: motion.camera_plan,
    timeline: motion.timeline,
  },
  null,
  2
)}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}

const btnStyle: React.CSSProperties = {
  background: canvasTokens.surfaceElevated,
  border: `1px solid ${canvasTokens.border}`,
  color: canvasTokens.textPrimary,
  borderRadius: 6,
  padding: "4px 8px",
  cursor: "pointer",
  fontSize: 12,
};
