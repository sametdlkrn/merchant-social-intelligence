"use client";

import { useState } from "react";
import type { ContractScores, PublishabilityInfo } from "@/lib/contract/types";

export interface DebugDrawerProps {
  scores: ContractScores;
  publishability: PublishabilityInfo;
  storyFingerprint: string;
}

/**
 * Score panel lives inside a collapsed debug drawer, not the default view
 * (spec section 43) — social/graph-quality/candidate/novelty/alignment
 * scores are debug information, not something the default screen should
 * lead with.
 */
export function DebugDrawer({ scores, publishability, storyFingerprint }: DebugDrawerProps) {
  const [open, setOpen] = useState(false);

  return (
    <div className="rounded-md border border-border bg-surface/90 text-[11px]">
      <button
        className="w-full flex items-center justify-between px-2.5 py-1.5 text-textSecondary hover:text-textPrimary"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
      >
        <span className="font-medium tracking-wide">Scores</span>
        <span className="text-textMuted">{open ? "−" : "+"}</span>
      </button>
      {open ? (
        <div className="px-2.5 pb-2.5 pt-0.5 space-y-1 font-mono">
          <ScoreRow label="social" value={scores.social} />
          <ScoreRow label="graph_quality" value={scores.graph_quality} />
          <ScoreRow label="story_candidate" value={scores.story_candidate} />
          <ScoreRow label="novelty" value={scores.novelty} />
          <ScoreRow label="alignment" value={scores.story_pattern_alignment} />
          <div className="pt-1.5 mt-1.5 border-t border-border text-textMuted">
            publishability: <span className="text-textSecondary">{publishability.label}</span>
          </div>
          {publishability.code ? (
            <div className="text-textMuted">
              reason: <span className="text-textSecondary">{publishability.code}</span>
            </div>
          ) : null}
          {publishability.summary ? <div className="text-textMuted leading-snug">{publishability.summary}</div> : null}
          <div className="text-textMuted">
            fingerprint: <span className="text-textSecondary">{storyFingerprint || "—"}</span>
          </div>
        </div>
      ) : null}
    </div>
  );
}

function ScoreRow({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-center justify-between text-textSecondary">
      <span className="text-textMuted">{label}</span>
      <span>{value}</span>
    </div>
  );
}
