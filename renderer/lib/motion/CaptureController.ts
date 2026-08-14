import type { MotionTimelineEvent } from "./MotionContract";
import type { PositionedNode } from "@/lib/layout";

/**
 * Scene state machine (spec section 75). A pure function of playhead time
 * + the timeline's own SCENE_INTRO/FINAL_HOLD/SCENE_OUTRO event windows —
 * both preview and capture derive state from this SAME function, so they
 * can never disagree about what's on screen at a given ms.
 */
export type SceneState = "IDLE" | "PREPARING" | "INTRO" | "PLAYING" | "HOLD" | "OUTRO" | "COMPLETE";

export function sceneStateForTime(tMs: number, timeline: MotionTimelineEvent[], totalDurationMs: number, ready: boolean): SceneState {
  if (!ready) return "PREPARING";
  if (tMs >= totalDurationMs) return "COMPLETE";
  const intro = timeline.find((e) => e.type === "SCENE_INTRO");
  const hold = timeline.find((e) => e.type === "FINAL_HOLD");
  const outro = timeline.find((e) => e.type === "SCENE_OUTRO");
  if (intro && tMs >= intro.start_ms && tMs < intro.end_ms) return "INTRO";
  if (outro && tMs >= outro.start_ms && tMs < outro.end_ms) return "OUTRO";
  if (hold && tMs >= hold.start_ms && tMs < hold.end_ms) return "HOLD";
  return "PLAYING";
}

/**
 * Capture readiness gate (spec section 65 — capture must not start before
 * fonts/layout/motion init complete). All three flags must be explicitly
 * set true; there is no default-ready state.
 */
export interface CaptureReadiness {
  fontsLoaded: boolean;
  layoutComputed: boolean;
  motionInitialized: boolean;
}

export const NOT_READY: CaptureReadiness = { fontsLoaded: false, layoutComputed: false, motionInitialized: false };

export function isCaptureReady(readiness: CaptureReadiness): boolean {
  return readiness.fontsLoaded && readiness.layoutComputed && readiness.motionInitialized;
}

/**
 * Layout freeze (spec section 66): once capture begins, node positions are
 * snapshotted and never recomputed for the remainder of that capture, even
 * if the underlying layout engine would produce different coordinates on
 * a later call (e.g. a different node ordering tie-break).
 */
export interface LayoutFreezeState {
  frozen: boolean;
  positions: PositionedNode[] | null;
}

export const LAYOUT_UNFROZEN: LayoutFreezeState = { frozen: false, positions: null };

export function freezeLayout(positions: PositionedNode[]): LayoutFreezeState {
  // Defensive copy — the returned snapshot must never be affected by
  // mutations to the array/objects the caller passed in.
  return { frozen: true, positions: positions.map((p) => ({ ...p })) };
}

export function positionsForRender(freeze: LayoutFreezeState, livePositions: PositionedNode[]): PositionedNode[] {
  return freeze.frozen && freeze.positions ? freeze.positions : livePositions;
}

/**
 * Interaction freeze (spec section 67): while capturing, pan/zoom/hover/
 * selection must be disabled — the camera is driven ONLY by the motion
 * engine. This is a tiny pure predicate so components/tests don't need to
 * duplicate the "am I currently capturing" branch.
 */
export function interactionsAllowed(isCapturing: boolean): boolean {
  return !isCapturing;
}
