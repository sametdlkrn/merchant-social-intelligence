"use client";

import type { RendererContract } from "@/lib/contract/types";
import { brandTokens } from "@/lib/theme/tokens";

export interface StoryHeaderProps {
  contract: RendererContract;
}

/**
 * Minimal top-of-screen story header (spec section 42): headline, hook,
 * archetype, publishability. Deliberately small — the graph stays the
 * primary focus of the screen (spec section 5).
 */
export function StoryHeader({ contract }: StoryHeaderProps) {
  const notPublishable = contract.publishability.label === "SKIP";

  return (
    <header className="flex flex-col gap-1.5 px-5 pt-4 pb-3 border-b border-border">
      <div className="flex items-center gap-2">
        <span className="text-[11px] font-semibold tracking-widest text-accent uppercase">{brandTokens.name}</span>
        <span className="text-textMuted">/</span>
        <span className="text-[11px] text-textSecondary">{contract.store}</span>
        {contract.story_archetype ? (
          <span className="ml-auto rounded-full border border-border px-2 py-0.5 text-[10px] uppercase tracking-wide text-textSecondary">
            {contract.story_archetype}
          </span>
        ) : null}
        {notPublishable ? (
          <span className="rounded-full border border-[#5c2a37] bg-[#2a1319] px-2 py-0.5 text-[10px] uppercase tracking-wide text-[#f2617a]">
            Not publishable
          </span>
        ) : null}
      </div>
      {contract.headline ? <h1 className="text-lg font-semibold text-textPrimary leading-snug">{contract.headline}</h1> : null}
      {contract.hook ? <p className="text-sm text-textSecondary leading-snug max-w-2xl">{contract.hook}</p> : null}
    </header>
  );
}
