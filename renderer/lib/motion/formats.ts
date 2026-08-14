import type { SafeZone, SocialFormat } from "./MotionContract";

/**
 * Logical target resolutions (spec section 5). Not tied 1:1 to CSS pixels —
 * the preview renders at a scaled-down CSS size, capture renders at the
 * real target resolution (spec section 53 — no upscale from a lower
 * internal capture size).
 */
export const FORMAT_RESOLUTIONS: Record<SocialFormat, { w: number; h: number }> = {
  "9:16": { w: 1080, h: 1920 },
  "4:5": { w: 1080, h: 1350 },
  "1:1": { w: 1080, h: 1080 },
  "16:9": { w: 1920, h: 1080 },
};

export const DEFAULT_SOCIAL_FORMAT: SocialFormat = "9:16";

/**
 * Safe zones (spec section 6) — fixed per-format padding reserved for
 * platform chrome (top), caption/UI (bottom), and action icons (right).
 * Story nodes must never be planned to sit inside these bands; the
 * CameraPlanner reads these fractions when fitting node bounds into frame.
 */
/**
 * Trimmed down from V8's original bands (V8.5 section 5 — the old bands
 * left so much reserved space that even a perfectly-framed graph could
 * never clear the 60% occupancy floor). Still reserves real space for
 * platform chrome/caption/action icons, just no longer at the expense of
 * the graph itself.
 */
export const SAFE_ZONES: Record<SocialFormat, SafeZone> = {
  "9:16": { top: 0.07, bottom: 0.13, left: 0.04, right: 0.09 },
  "4:5": { top: 0.06, bottom: 0.1, left: 0.04, right: 0.06 },
  "1:1": { top: 0.05, bottom: 0.08, left: 0.04, right: 0.05 },
  "16:9": { top: 0.04, bottom: 0.07, left: 0.04, right: 0.05 },
};

export function safeZoneFor(format: SocialFormat): SafeZone {
  return SAFE_ZONES[format];
}

export function resolutionFor(format: SocialFormat): { w: number; h: number } {
  return FORMAT_RESOLUTIONS[format];
}
