import type { BackgroundMode, DensityMode, MotionPreset } from "./MotionContract";

/** Motion preset tuning (spec sections 37-40, V8.5 sections 8, 30-32).
 * Pure presentation knobs — no effect on which story/claims are shown,
 * only on pacing/visual intensity and how much real background context
 * gets pulled in. */
export interface MotionPresetConfig {
  cameraSpeedMultiplier: number; // >1 = slower camera moves (longer duration)
  edgeAnimationIntensity: "low" | "medium" | "high";
  backgroundMode: BackgroundMode;
  densityMode: DensityMode;
  neighborhoodHops: number;
  storyPathHighlightStrength: "normal" | "strong";
  minCameraKeyframes: number;
}

export const MOTION_PRESETS: Record<MotionPreset, MotionPresetConfig> = {
  CALM: {
    cameraSpeedMultiplier: 1.4,
    edgeAnimationIntensity: "low",
    backgroundMode: "LOCAL_NEIGHBORHOOD",
    densityMode: "MINIMAL",
    neighborhoodHops: 1,
    storyPathHighlightStrength: "normal",
    minCameraKeyframes: 3,
  },
  ANALYTICAL: {
    cameraSpeedMultiplier: 1.0,
    edgeAnimationIntensity: "medium",
    backgroundMode: "LOCAL_NEIGHBORHOOD",
    densityMode: "BALANCED",
    neighborhoodHops: 1,
    storyPathHighlightStrength: "normal",
    minCameraKeyframes: 3,
  },
  DENSE_INTELLIGENCE: {
    cameraSpeedMultiplier: 0.9,
    edgeAnimationIntensity: "high",
    backgroundMode: "EXPLORE_CONTEXT",
    densityMode: "DENSE",
    neighborhoodHops: 2,
    storyPathHighlightStrength: "strong",
    minCameraKeyframes: 4,
  },
  /**
   * Showcase default (spec V8.5 section 30) — the preset the "dense
   * intelligence network" reference feeling is built around: real
   * background network visible, small cards, a clearly-emphasized story
   * path, several deliberate (not gimmicky) camera moves.
   */
  DENSE_RESEARCH: {
    cameraSpeedMultiplier: 1.0,
    edgeAnimationIntensity: "medium",
    backgroundMode: "LOCAL_NEIGHBORHOOD",
    densityMode: "DENSE",
    neighborhoodHops: 2,
    storyPathHighlightStrength: "strong",
    minCameraKeyframes: 5,
  },
};

export const DEFAULT_MOTION_PRESET: MotionPreset = "DENSE_RESEARCH";

export function motionPresetConfig(preset: MotionPreset): MotionPresetConfig {
  return MOTION_PRESETS[preset];
}
