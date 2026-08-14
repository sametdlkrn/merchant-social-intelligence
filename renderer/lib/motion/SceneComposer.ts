import { applyDomainVisibility, type DomainVisibilityMode } from "@/lib/explore/domainPrivacy";
import type { BackgroundMode, BrandingMode, CaptionPlacement, DensityMode } from "./MotionContract";
import { motionPresetConfig } from "./motionPresets";
import type { MotionPreset } from "./MotionContract";
import { findRealContextForStore, type ContextSource } from "./contextSource";

export interface SceneBackground {
  context: ContextSource | null;
  opacity: number;
  modeUsed: BackgroundMode;
  fellBack: boolean;
  fallbackReason: string | null;
}

/** Density mode -> how many real context nodes get pulled in (spec V8.5
 * section 8). MINIMAL never shows background context at all — that's the
 * ONLY mode the old "2 cards + 1 card" look is acceptable in (spec
 * section 31). */
const MAX_NODES_BY_DENSITY: Record<DensityMode, number> = {
  MINIMAL: 0,
  BALANCED: 28,
  DENSE: 64,
};

const OPACITY_BY_DENSITY: Record<DensityMode, number> = {
  MINIMAL: 0,
  BALANCED: 0.3,
  DENSE: 0.38,
};

/**
 * Resolves which REAL background nodes render behind the story (spec V8.5
 * sections 6-7, 28-29). Sources from the matching V7 Explore fixture via
 * `findRealContextForStore` — never fabricates a node. When no real
 * context exists for this store, logs `DENSITY_INSUFFICIENT` via
 * `fallbackReason` rather than inventing one (spec section 7).
 */
export function composeBackground(mode: BackgroundMode, densityMode: DensityMode, store: string, maxContextNodesOverride?: number): SceneBackground {
  if (mode === "STORY_ONLY" || densityMode === "MINIMAL") {
    return { context: null, opacity: 0, modeUsed: "STORY_ONLY", fellBack: false, fallbackReason: null };
  }

  const maxNodes = maxContextNodesOverride ?? MAX_NODES_BY_DENSITY[densityMode];
  const context = findRealContextForStore(store, maxNodes);

  if (!context) {
    // eslint-disable-next-line no-console
    console.warn(`[motion] DENSITY_INSUFFICIENT — no real Explore context found for store "${store}"; rendering story alone rather than fabricating background nodes.`);
    return { context: null, opacity: 0, modeUsed: "STORY_ONLY", fellBack: true, fallbackReason: "DENSITY_INSUFFICIENT" };
  }

  return { context, opacity: OPACITY_BY_DENSITY[densityMode], modeUsed: mode, fellBack: false, fallbackReason: null };
}

export interface SceneBranding {
  show: boolean;
  logoSlot: boolean;
  watermark: boolean;
  label: string;
}

/** Branding composition (spec sections 28-29, 87) — respects the SAME
 * domain-visibility config Explore mode uses, never a motion-only rule. */
export function composeBranding(mode: BrandingMode, storeLabel: string, domainVisibility: DomainVisibilityMode): SceneBranding {
  const label = applyDomainVisibility(storeLabel, domainVisibility);
  switch (mode) {
    case "NONE":
      return { show: false, logoSlot: false, watermark: false, label };
    case "STANDARD":
      return { show: true, logoSlot: true, watermark: true, label };
    case "MINIMAL":
    default:
      return { show: true, logoSlot: false, watermark: true, label };
  }
}

/**
 * Dynamic caption placement (spec section 27) — falls back to
 * OVERLAY_CARD when the background is dense enough that a fixed top/bottom
 * band would compete with visible nodes.
 */
export function chooseCaptionPlacement(defaultPlacement: CaptionPlacement, backgroundNodeCount: number): CaptionPlacement {
  if (backgroundNodeCount > 32 && defaultPlacement !== "OVERLAY_CARD") return "OVERLAY_CARD";
  return defaultPlacement;
}

/** Text density guard (spec section 26) — headline/hook capped at ~2 lines
 * worth of characters, preferring a hard truncation over wrapping into a
 * third line. Approximate (character-count based), not real text layout. */
const MAX_CAPTION_CHARS = 90; // ~2 lines at typical social caption sizing

export function truncateForCaption(text: string): string {
  if (text.length <= MAX_CAPTION_CHARS) return text;
  return `${text.slice(0, MAX_CAPTION_CHARS - 1).trimEnd()}…`;
}

export function edgeAnimationIntensityFor(preset: MotionPreset): "low" | "medium" | "high" {
  return motionPresetConfig(preset).edgeAnimationIntensity;
}
