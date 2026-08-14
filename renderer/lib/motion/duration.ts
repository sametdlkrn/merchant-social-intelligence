import { DEFAULT_MAX_DURATION_MS } from "./MotionContract";

/**
 * Minimum production social-export duration (spec V8.5 section 3). A
 * 5-second "3 boxes and done" video is explicitly no longer an acceptable
 * default output — only an explicit `shortPreview` override may go below
 * this floor, and only for fast dev iteration, never for a real export.
 */
export const MIN_SOCIAL_DURATION_MS = 10_000;
export const SHORT_PREVIEW_DURATION_MS = 5_000;

export interface DurationOptions {
  shortPreview?: boolean;
}

/**
 * Story-length -> duration heuristic (spec V8.5 section 3 bands: simple
 * 10-12s / normal 12-15s / complex 15-18s / dense-explore 15-20s). Still a
 * presentation pacing heuristic, not a claim about the story — just no
 * longer allowed to collapse to a near-empty 5s clip by default.
 */
export function durationForBeatCount(beatCount: number, maxMs: number = DEFAULT_MAX_DURATION_MS, options: DurationOptions = {}): number {
  if (options.shortPreview) return SHORT_PREVIEW_DURATION_MS;

  let ms: number;
  if (beatCount <= 2) ms = 11_000; // simple story: 10-12s band
  else if (beatCount === 3) ms = 13_500; // normal story: 12-15s band
  else if (beatCount === 4) ms = 16_500; // complex story: 15-18s band
  else ms = 18_000; // dense explore: 15-20s band

  ms = Math.max(ms, MIN_SOCIAL_DURATION_MS);
  return Math.min(ms, maxMs);
}
