"use client";

import type { CaptionPlacement, SafeZone } from "@/lib/motion/MotionContract";
import { canvasTokens } from "@/lib/theme/tokens";

export interface StoryCaptionProps {
  text: string;
  placement: CaptionPlacement;
  safeZone: SafeZone;
}

/**
 * Headline/hook overlay (spec sections 24-27, 58). Kept as its own
 * component specifically so it can later grow into a subtitle/caption
 * engine without touching MotionPreview's rendering logic. Max-2-line
 * text density guard is applied upstream (`truncateForCaption`) — this
 * component only positions text within the safe zone, it never re-wraps.
 */
export function StoryCaption({ text, placement, safeZone }: StoryCaptionProps) {
  const base: React.CSSProperties = {
    position: "absolute",
    left: `${safeZone.left * 100}%`,
    right: `${safeZone.right * 100}%`,
    color: canvasTokens.textPrimary,
    fontSize: 15,
    fontWeight: 600,
    lineHeight: 1.3,
    textAlign: "center",
    display: "-webkit-box",
    WebkitLineClamp: 2,
    WebkitBoxOrient: "vertical",
    overflow: "hidden",
    textShadow: "0 1px 6px rgba(0,0,0,0.6)",
  };

  if (placement === "TOP") {
    return <div style={{ ...base, top: `${safeZone.top * 100}%` }}>{text}</div>;
  }
  if (placement === "OVERLAY_CARD") {
    return (
      <div
        style={{
          ...base,
          bottom: `${safeZone.bottom * 100}%`,
          background: "rgba(10,12,16,0.72)",
          border: `1px solid ${canvasTokens.border}`,
          borderRadius: 10,
          padding: "10px 14px",
        }}
      >
        {text}
      </div>
    );
  }
  // BOTTOM (default)
  return <div style={{ ...base, bottom: `${safeZone.bottom * 100}%` }}>{text}</div>;
}
