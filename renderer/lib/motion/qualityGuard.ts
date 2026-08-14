import { MIN_SOCIAL_DURATION_MS } from "./duration";

/** Capture quality guard (spec V8.5 section 36) — checked before a
 * production export, never silently downgraded. A production preset that
 * fails any of these produces a warning/error rather than a silently
 * under-baked video. */
export interface QualityGuardInput {
  durationMs: number;
  fps: number;
  graphOccupancy: number; // 0-1, peak across the camera plan
  hasStoryPath: boolean;
  cameraKeyframeCount: number; // meaningful transitions, see countMeaningfulCameraTransitions
  isShortPreview: boolean;
}

export interface QualityGuardResult {
  ok: boolean;
  issues: string[];
}

const MIN_PRODUCTION_FPS = 30;
const MIN_GRAPH_OCCUPANCY = 0.6;
const MIN_CAMERA_KEYFRAMES = 2;

export function runCaptureQualityGuard(input: QualityGuardInput): QualityGuardResult {
  const issues: string[] = [];

  if (!input.isShortPreview && input.durationMs < MIN_SOCIAL_DURATION_MS) {
    issues.push(`duration ${input.durationMs}ms is below the production minimum of ${MIN_SOCIAL_DURATION_MS}ms`);
  }
  if (!input.isShortPreview && input.fps < MIN_PRODUCTION_FPS) {
    issues.push(`fps ${input.fps} is below the production minimum of ${MIN_PRODUCTION_FPS} — 15fps is debug-preview only`);
  }
  if (input.graphOccupancy < MIN_GRAPH_OCCUPANCY) {
    issues.push(`graph occupancy ${(input.graphOccupancy * 100).toFixed(0)}% is below the minimum of ${MIN_GRAPH_OCCUPANCY * 100}%`);
  }
  if (!input.hasStoryPath) {
    issues.push("no story path is present");
  }
  if (input.cameraKeyframeCount < MIN_CAMERA_KEYFRAMES) {
    issues.push(`only ${input.cameraKeyframeCount} meaningful camera transition(s) — need at least ${MIN_CAMERA_KEYFRAMES}`);
  }

  return { ok: issues.length === 0, issues };
}
