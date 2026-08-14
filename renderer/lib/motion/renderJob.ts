/**
 * VideoRenderJob abstraction (spec section 61) — a local synchronous/async
 * job object, NOT a queue infrastructure. One job = one capture-to-MP4
 * attempt for one (story, platform, format) combination.
 */
export type RenderJobState = "QUEUED" | "PREPARING" | "CAPTURING" | "ENCODING" | "COMPLETED" | "FAILED";

export interface RenderJobProgress {
  state: RenderJobState;
  framesCaptured: number;
  totalFrames: number;
  message: string;
  error: string | null;
  cancelled: boolean;
}

export function initialRenderJobProgress(totalFrames: number): RenderJobProgress {
  return { state: "QUEUED", framesCaptured: 0, totalFrames, message: "Queued", error: null, cancelled: false };
}

const VALID_TRANSITIONS: Record<RenderJobState, RenderJobState[]> = {
  QUEUED: ["PREPARING", "FAILED"],
  PREPARING: ["CAPTURING", "FAILED"],
  CAPTURING: ["ENCODING", "FAILED"],
  ENCODING: ["COMPLETED", "FAILED"],
  COMPLETED: [],
  FAILED: [],
};

export class InvalidRenderJobTransitionError extends Error {}

/**
 * A pure state-transition function (spec section 61's state list) — kept
 * separate from the actual capture/ffmpeg side effects so the state
 * machine itself is unit-testable without spawning a browser or ffmpeg.
 */
export function advanceRenderJob(progress: RenderJobProgress, next: RenderJobState, patch: Partial<RenderJobProgress> = {}): RenderJobProgress {
  if (progress.cancelled) {
    return { ...progress, ...patch };
  }
  const allowed = VALID_TRANSITIONS[progress.state];
  if (!allowed.includes(next)) {
    throw new InvalidRenderJobTransitionError(`Cannot move render job from ${progress.state} to ${next}`);
  }
  return { ...progress, state: next, ...patch };
}

/** Cancellation (spec section 63) — marks the job cancelled; the capture
 * loop is expected to check `progress.cancelled` between frames and stop
 * (spec section 64's failure-safety requirement: cleanup + no crash). */
export function cancelRenderJob(progress: RenderJobProgress): RenderJobProgress {
  if (progress.state === "COMPLETED" || progress.state === "FAILED") return progress;
  return { ...progress, cancelled: true, state: "FAILED", error: "Cancelled by user", message: "Cancelled" };
}

export function failRenderJob(progress: RenderJobProgress, error: string): RenderJobProgress {
  return { ...progress, state: "FAILED", error, message: `Failed: ${error}` };
}
