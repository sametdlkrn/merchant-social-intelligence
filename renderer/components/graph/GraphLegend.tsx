"use client";

import { useState } from "react";
import { semanticGroupTokens } from "@/lib/theme/tokens";
import type { SemanticGroup } from "@/lib/contract/types";

const LEGEND_GROUPS: SemanticGroup[] = ["EVIDENCE", "STRENGTH", "WEAKNESS", "PATTERN", "RISK", "OPPORTUNITY", "RECOMMENDATION"];

/** Minimal, default-collapsed legend (spec section 32). */
export function GraphLegend() {
  const [open, setOpen] = useState(false);

  return (
    <div className="rounded-md border border-border bg-surface/90 text-[11px]">
      <button
        className="w-full flex items-center justify-between px-2.5 py-1.5 text-textSecondary hover:text-textPrimary"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
      >
        <span className="font-medium tracking-wide">Legend</span>
        <span className="text-textMuted">{open ? "−" : "+"}</span>
      </button>
      {open ? (
        <ul className="px-2.5 pb-2 pt-0.5 space-y-1">
          {LEGEND_GROUPS.map((group) => {
            const token = semanticGroupTokens[group];
            return (
              <li key={group} className="flex items-center gap-2 text-textSecondary">
                <span className="inline-block h-2 w-2 rounded-sm" style={{ background: token.accent }} aria-hidden />
                {token.label}
              </li>
            );
          })}
        </ul>
      ) : null}
    </div>
  );
}
