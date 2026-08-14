"use client";

import { useState } from "react";
import { validateRendererContract } from "@/lib/contract/schema";
import { StoryHeader } from "./StoryHeader";
import { StoryGraph } from "./StoryGraph";
import { PreviewFrame } from "./PreviewFrame";
import { FixtureSwitcher } from "./FixtureSwitcher";
import { LoadingState, InvalidContractState } from "./RendererStates";
import { FIXTURES } from "@/lib/fixtures";

export interface IntelligenceGraphProps {
  /** Raw, unvalidated payload — as it would arrive from the backend. */
  raw: unknown;
  loading?: boolean;
  fixtureKey?: string;
  onSelectFixture?: (key: string) => void;
}

/**
 * Top-level screen (spec section 5): brand strip + story header, then the
 * graph canvas as the dominant element, with legend/controls tucked into
 * corners rather than a dashboard of panels.
 */
export function IntelligenceGraph({ raw, loading, fixtureKey, onSelectFixture }: IntelligenceGraphProps) {
  const [showFixtures] = useState(process.env.NODE_ENV !== "production");

  if (loading) {
    return (
      <div className="flex h-screen flex-col bg-canvas">
        <LoadingState />
      </div>
    );
  }

  const result = validateRendererContract(raw);

  return (
    <div className="flex h-screen flex-col bg-canvas text-textPrimary">
      {result.ok ? <StoryHeader contract={result.contract} /> : null}

      {showFixtures && onSelectFixture ? (
        <div className="px-5 pt-2">
          <FixtureSwitcher activeKey={fixtureKey ?? FIXTURES[0].key} onSelect={onSelectFixture} />
        </div>
      ) : null}

      <div className="flex-1 min-h-0 p-3">
        {result.ok ? (
          <PreviewFrame>
            <StoryGraph contract={result.contract} />
          </PreviewFrame>
        ) : (
          <InvalidContractState result={result} />
        )}
      </div>
    </div>
  );
}
