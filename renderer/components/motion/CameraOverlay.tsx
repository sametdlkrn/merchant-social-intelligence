"use client";

import type { CameraKeyframe } from "@/lib/motion/MotionContract";
import type { SceneState } from "@/lib/motion/CaptureController";
import { canvasTokens } from "@/lib/theme/tokens";

export interface CameraOverlayProps {
  keyframe: CameraKeyframe | null;
  sceneState: SceneState;
  tMs: number;
  durationMs: number;
  occupancy?: number;
}

/** Dev-only debug overlay (spec section 90 "Motion Contract Debugger" —
 * the always-visible slice of it; the full drawer lives in TimelineControls). */
export function CameraOverlay({ keyframe, sceneState, tMs, durationMs, occupancy }: CameraOverlayProps) {
  return (
    <div
      style={{
        position: "absolute",
        top: 8,
        left: 8,
        fontSize: 10,
        fontFamily: "monospace",
        color: canvasTokens.textSecondary,
        background: "rgba(10,12,16,0.72)",
        border: `1px solid ${canvasTokens.border}`,
        borderRadius: 6,
        padding: "6px 8px",
        lineHeight: 1.5,
        pointerEvents: "none",
      }}
    >
      <div>scene: {sceneState}</div>
      <div>t: {Math.round(tMs)}ms / {durationMs}ms</div>
      {keyframe && (
        <div>
          cam: {keyframe.mode} zoom={keyframe.zoom.toFixed(2)} x={keyframe.x.toFixed(0)} y={keyframe.y.toFixed(0)}
        </div>
      )}
      {occupancy !== undefined && <div>occupancy: {(occupancy * 100).toFixed(0)}%</div>}
    </div>
  );
}
