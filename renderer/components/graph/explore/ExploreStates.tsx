"use client";

import type { ReactNode } from "react";
import type { ExploreScope } from "@/lib/contract/exploreTypes";
import type { ExploreContractValidationResult } from "@/lib/contract/exploreSchema";
import { SUPPORTED_EXPLORE_CONTRACT_VERSION } from "@/lib/contract/exploreTypes";

/** Error/empty states for Explore mode (spec section 60). */

export function InvalidExploreContractState({ result }: { result: Extract<ExploreContractValidationResult, { ok: false }> }) {
  if (result.reason === "UNSUPPORTED_VERSION") {
    return (
      <Shell
        title="Unsupported Explore contract version"
        detail={`This renderer supports Explore contract v${SUPPORTED_EXPLORE_CONTRACT_VERSION}, but received v${result.foundVersion}.`}
        tone="warn"
      />
    );
  }
  return (
    <Shell
      title="Invalid Explore contract"
      detail="The payload doesn't match the expected Explore shape."
      tone="error"
      extra={
        <ul className="mt-2 space-y-0.5 font-mono text-[10.5px] text-textMuted max-h-40 overflow-auto">
          {result.issues.slice(0, 12).map((issue) => (
            <li key={issue}>{issue}</li>
          ))}
        </ul>
      }
    />
  );
}

export function EmptyExploreState({ scope }: { scope: ExploreScope }) {
  return (
    <div className="flex h-full items-center justify-center">
      <Shell title="No network to explore" detail={`No nodes were returned for ${scope.type} scope "${scope.label || scope.id}".`} tone="neutral" />
    </div>
  );
}

export function TooLargeGraphWarning({ count }: { count: number }) {
  return (
    <div className="pointer-events-none absolute left-1/2 top-3 -translate-x-1/2 rounded-md border border-[#5c4f26] bg-[#241f10] px-3 py-1.5 text-[11px] text-[#e8c15c]">
      Large graph ({count.toLocaleString()} nodes) — performance may be reduced.
    </div>
  );
}

export function LayoutFailedState({ message }: { message: string }) {
  return <Shell title="Layout failed" detail={message} tone="error" />;
}

export function RendererFailedState({ message }: { message: string }) {
  return <Shell title="Renderer failed" detail={message} tone="error" />;
}

function Shell({ title, detail, tone, extra }: { title: string; detail: string; tone: "warn" | "error" | "neutral"; extra?: ReactNode }) {
  const accent = tone === "error" ? "#f2617a" : tone === "warn" ? "#e8c15c" : "#5b6172";
  return (
    <div className="flex h-full items-center justify-center p-8">
      <div className="max-w-md rounded-lg border border-border bg-surface/80 p-5 text-center">
        <div className="text-sm font-semibold mb-1.5" style={{ color: accent }}>
          {title}
        </div>
        <p className="text-[12px] text-textSecondary leading-relaxed">{detail}</p>
        {extra}
      </div>
    </div>
  );
}
