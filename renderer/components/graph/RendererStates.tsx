"use client";

import type { ReactNode } from "react";
import type { ContractValidationResult } from "@/lib/contract/schema";
import { SUPPORTED_RENDERER_CONTRACT_VERSION } from "@/lib/contract/types";

export function LoadingState() {
  return (
    <div className="flex h-full items-center justify-center text-textMuted text-sm">
      <span className="animate-pulse">Loading intelligence graph…</span>
    </div>
  );
}

export function InvalidContractState({ result }: { result: Extract<ContractValidationResult, { ok: false }> }) {
  if (result.reason === "UNSUPPORTED_VERSION") {
    return (
      <StateShell
        title="Unsupported renderer contract version"
        detail={`This renderer supports contract v${SUPPORTED_RENDERER_CONTRACT_VERSION}, but received v${result.foundVersion}. Update the renderer or downgrade the backend contract.`}
        tone="warn"
      />
    );
  }
  return (
    <StateShell
      title="Invalid renderer contract"
      detail="The payload doesn't match the expected shape."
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

export function EmptyGraphState({ storyState }: { storyState: string }) {
  return (
    <StateShell
      title="No graph to render"
      detail={
        storyState === "OBSERVATION_ONLY"
          ? "Only raw observations exist for this store — no evidenced relationship or story yet."
          : `story_state is "${storyState}" — no winning story graph was produced.`
      }
      tone="neutral"
    />
  );
}

function StateShell({ title, detail, tone, extra }: { title: string; detail: string; tone: "warn" | "error" | "neutral"; extra?: ReactNode }) {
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
