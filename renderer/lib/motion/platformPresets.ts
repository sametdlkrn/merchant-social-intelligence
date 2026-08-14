import type { BrandingMode, CaptionPlacement, MotionPreset, SocialFormat } from "./MotionContract";

/**
 * Platform presets (spec section 41-42): PRESENTATION only. A platform
 * preset must never change which nodes/edges/claims are shown — only
 * format/safe-zone-derived caption placement/default duration/motion
 * preset defaults.
 */
export type Platform = "X" | "LinkedIn" | "Instagram" | "TikTok" | "YouTubeShorts";

export interface PlatformPresetConfig {
  format: SocialFormat;
  defaultDurationMs: number;
  captionPlacement: CaptionPlacement;
  motionPreset: MotionPreset;
  brandingMode: BrandingMode;
}

export const PLATFORM_PRESETS: Record<Platform, PlatformPresetConfig> = {
  X: { format: "16:9", defaultDurationMs: 9000, captionPlacement: "BOTTOM", motionPreset: "ANALYTICAL", brandingMode: "MINIMAL" },
  LinkedIn: { format: "1:1", defaultDurationMs: 10000, captionPlacement: "BOTTOM", motionPreset: "CALM", brandingMode: "STANDARD" },
  Instagram: { format: "9:16", defaultDurationMs: 9000, captionPlacement: "TOP", motionPreset: "ANALYTICAL", brandingMode: "MINIMAL" },
  TikTok: { format: "9:16", defaultDurationMs: 8000, captionPlacement: "OVERLAY_CARD", motionPreset: "DENSE_INTELLIGENCE", brandingMode: "MINIMAL" },
  YouTubeShorts: { format: "9:16", defaultDurationMs: 12000, captionPlacement: "TOP", motionPreset: "ANALYTICAL", brandingMode: "STANDARD" },
};

export function platformPreset(platform: Platform): PlatformPresetConfig {
  return PLATFORM_PRESETS[platform];
}
