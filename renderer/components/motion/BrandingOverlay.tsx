"use client";

import type { BrandingMode, SafeZone } from "@/lib/motion/MotionContract";
import type { SceneBranding } from "@/lib/motion/SceneComposer";
import { brandTokens, canvasTokens } from "@/lib/theme/tokens";

export interface BrandingOverlayProps {
  branding: SceneBranding;
  safeZone: SafeZone;
  mode: BrandingMode;
}

/**
 * Branding layer (spec sections 28-31, 87). Anchored to a safe-zone
 * corner so it never sits over story nodes; never a full-frame watermark.
 * Domain visibility (`branding.label`) already reflects the SAME
 * SHOW/ANONYMIZE/HIDE_DOMAIN config Explore mode uses.
 */
export function BrandingOverlay({ branding, safeZone, mode }: BrandingOverlayProps) {
  return (
    <div
      style={{
        position: "absolute",
        right: `${safeZone.right * 100}%`,
        bottom: `${safeZone.bottom * 100}%`,
        display: "flex",
        flexDirection: "column",
        alignItems: "flex-end",
        gap: 2,
        pointerEvents: "none",
      }}
    >
      {branding.logoSlot && (
        <div style={{ fontSize: 10, fontWeight: 700, color: brandTokens.accent, letterSpacing: 0.4 }}>{brandTokens.shortName}</div>
      )}
      {mode !== "NONE" && (
        <div style={{ fontSize: 10, color: canvasTokens.textSecondary }}>{brandTokens.name}</div>
      )}
      {branding.watermark && (
        <div style={{ fontSize: 9, color: canvasTokens.textMuted }}>{branding.label}</div>
      )}
    </div>
  );
}
