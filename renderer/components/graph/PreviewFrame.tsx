"use client";

import { type ReactNode, useState } from "react";

export type SocialRatio = "16:9" | "1:1" | "4:5" | "9:16" | "full";

const RATIOS: { key: SocialRatio; label: string; aspect: string | null }[] = [
  { key: "full", label: "Full", aspect: null },
  { key: "16:9", label: "16:9", aspect: "16 / 9" },
  { key: "1:1", label: "1:1", aspect: "1 / 1" },
  { key: "4:5", label: "4:5", aspect: "4 / 5" },
  { key: "9:16", label: "9:16", aspect: "9 / 16" },
];

/**
 * Social capture ratio preview (spec sections 45-46). Preview-only — no
 * export/screenshot/video pipeline exists yet (spec section 47). Frames
 * the graph canvas inside a fixed-aspect container so the eventual social
 * export knows what it will need to capture.
 */
export function PreviewFrame({ children }: { children: ReactNode }) {
  const [ratio, setRatio] = useState<SocialRatio>("full");
  const active = RATIOS.find((r) => r.key === ratio)!;

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-1 px-1 pb-2">
        <span className="text-[10px] text-textMuted uppercase tracking-wide mr-1">Preview</span>
        {RATIOS.map((r) => (
          <button
            key={r.key}
            onClick={() => setRatio(r.key)}
            className={`px-2 py-0.5 rounded text-[10.5px] border ${
              ratio === r.key ? "border-accent/50 text-accent bg-accent/10" : "border-transparent text-textSecondary hover:text-textPrimary"
            }`}
          >
            {r.label}
          </button>
        ))}
      </div>
      <div className="flex-1 min-h-0 flex items-center justify-center overflow-hidden">
        {active.aspect ? (
          <div
            className="h-full max-w-full rounded-lg border border-border overflow-hidden bg-canvas"
            style={{ aspectRatio: active.aspect }}
          >
            {children}
          </div>
        ) : (
          <div className="h-full w-full">{children}</div>
        )}
      </div>
    </div>
  );
}
