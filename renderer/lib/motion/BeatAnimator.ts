import type { MotionTimelineEvent } from "./MotionContract";

export interface NodeMotionState {
  opacity: number; // 0-1
  scale: number; // 0.96 -> 1 (spec section 18)
  translateY: number; // small upward settle, px-equivalent units
}

export interface EdgeMotionState {
  opacity: number;
  drawProgress: number; // 0-1, stroke-dasharray style reveal (spec section 19)
}

export interface MotionFrame {
  nodeStates: Map<string, NodeMotionState>;
  edgeStates: Map<string, EdgeMotionState>;
  activeEvent: MotionTimelineEvent | null;
}

function progressFor(event: MotionTimelineEvent, tMs: number): number {
  const span = event.end_ms - event.start_ms;
  if (span <= 0) return tMs >= event.start_ms ? 1 : 0;
  return clamp((tMs - event.start_ms) / span, 0, 1);
}

function clamp(v: number, min: number, max: number): number {
  return Math.min(Math.max(v, min), max);
}

/**
 * Pure, deterministic frame computation (spec section 46-47 "frame
 * scrubbing"/"deterministic playback"): the SAME (timeline, tMs) pair
 * always produces the SAME node/edge motion state, with no dependency on
 * real wall-clock time or component lifecycle — this is what makes the
 * timeline scrubber and the frame-by-frame video capture consistent.
 * Reveal is cumulative: once a node/edge has fully appeared, it stays
 * visible even after the playhead moves past that event's window.
 */
export function computeMotionFrame(timeline: MotionTimelineEvent[], tMs: number): MotionFrame {
  const nodeStates = new Map<string, NodeMotionState>();
  const edgeStates = new Map<string, EdgeMotionState>();
  let activeEvent: MotionTimelineEvent | null = null;

  for (const event of timeline) {
    if (tMs >= event.start_ms) activeEvent = event;
    const progress = progressFor(event, tMs);
    if (progress <= 0) continue;

    for (const id of event.node_ids) {
      const prior = nodeStates.get(id)?.opacity ?? 0;
      const merged = Math.max(prior, progress);
      nodeStates.set(id, { opacity: merged, scale: 0.96 + 0.04 * merged, translateY: (1 - merged) * 8 });
    }
    for (const id of event.edge_ids) {
      const prior = edgeStates.get(id)?.opacity ?? 0;
      const merged = Math.max(prior, progress);
      edgeStates.set(id, { opacity: merged, drawProgress: merged });
    }
  }

  return { nodeStates, edgeStates, activeEvent };
}
