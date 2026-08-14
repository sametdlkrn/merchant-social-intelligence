"use client";

import { useEffect, useRef, useState } from "react";
import type { StrictViewMode } from "@/lib/contract/exploreTypes";
import { validateRendererContract } from "@/lib/contract/schema";
import { validateExploreContract } from "@/lib/contract/exploreSchema";
import type { GraphRendererHandle } from "@/lib/renderer/GraphRenderer";
import { StoryHeader } from "./StoryHeader";
import { StoryGraph } from "./StoryGraph";
import { ExploreGraph } from "./explore/ExploreGraph";
import { PreviewFrame } from "./PreviewFrame";
import { InvalidContractState } from "./RendererStates";
import { InvalidExploreContractState } from "./explore/ExploreStates";
import { brandTokens } from "@/lib/theme/tokens";
import { captureModeConfig } from "@/lib/explore/captureMode";
import { FIXTURES, fixtureByKey } from "@/lib/fixtures";
import { EXPLORE_FIXTURES, exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

export interface GraphWorkspaceProps {
  /** Locks the workspace to one mode with no Story/Explore toggle — used
   * by the stable `/trust-gap` etc. (STORY) and `/explore/*` (EXPLORE)
   * regression routes, which each also lock the fixture key. */
  lockedMode?: StrictViewMode;
  initialStoryFixtureKey?: string;
  initialExploreFixtureKey?: string;
  /** Dev-only fixture switcher chips (mirrors V6's FixtureSwitcher pattern). */
  showFixtureSwitcher?: boolean;
  /** Passed straight through to `ExploreGraph` — see its own doc comment. */
  autoShowStoryOverlay?: boolean;
}

/**
 * Top-level STORY/EXPLORE workspace (V7 spec section 2). Owns which mode
 * is active, which fixture backs each mode, and the shared capture-mode
 * toggle; delegates all rendering to `StoryGraph` (V6, untouched behavior)
 * or `ExploreGraph` (new). Fixture-key-driven (rather than taking raw
 * contract JSON as a prop) specifically so "View as Story" (spec section
 * 26) can actually swap in the right STORY fixture, not just flip the
 * mode toggle.
 */
export function GraphWorkspace({
  lockedMode,
  initialStoryFixtureKey,
  initialExploreFixtureKey,
  showFixtureSwitcher,
  autoShowStoryOverlay,
}: GraphWorkspaceProps) {
  const [viewMode, setViewMode] = useState<StrictViewMode>(lockedMode ?? "STORY");
  const [storyFixtureKey, setStoryFixtureKey] = useState(initialStoryFixtureKey ?? FIXTURES[0].key);
  const [exploreFixtureKey, setExploreFixtureKey] = useState(initialExploreFixtureKey ?? EXPLORE_FIXTURES[0].key);
  const [captureMode, setCaptureMode] = useState(false);
  const rendererRef = useRef<GraphRendererHandle>(null);

  const storyFixture = fixtureByKey(storyFixtureKey) ?? FIXTURES[0];
  const exploreFixture = exploreFixtureByKey(exploreFixtureKey) ?? EXPLORE_FIXTURES[0];
  const storyResult = validateRendererContract(storyFixture.contract);
  const exploreResult = validateExploreContract(exploreFixture.contract);

  function handleViewAsStory(fixtureKey: string) {
    if (!fixtureByKey(fixtureKey)) return;
    setStoryFixtureKey(fixtureKey);
    setViewMode("STORY");
  }

  useEffect(() => {
    if (lockedMode) return;
    function onKeyDown(e: KeyboardEvent) {
      const target = e.target as HTMLElement | null;
      const typing = target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA");
      if (typing) return;
      if (e.key === "1") setViewMode("STORY");
      else if (e.key === "2") setViewMode("EXPLORE");
      else if (e.key.toLowerCase() === "f") rendererRef.current?.fit();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [lockedMode]);

  const config = captureModeConfig(captureMode);
  const devSwitcher = showFixtureSwitcher && process.env.NODE_ENV !== "production";

  return (
    <div className="flex h-screen flex-col bg-canvas text-textPrimary">
      {config.showHeadline ? (
        viewMode === "STORY" && storyResult.ok ? (
          <StoryHeader contract={storyResult.contract} />
        ) : (
          <ExploreHeader scope={exploreResult.ok ? exploreResult.contract.scope : null} captureBranding={config.showBranding} />
        )
      ) : null}

      {!config.hideToolbar ? (
        <div className="flex flex-wrap items-center gap-2 px-5 pt-2">
          <div className="flex items-center gap-1 rounded-md border border-border bg-surface/80 p-1">
            <button
              onClick={() => !lockedMode && setViewMode("STORY")}
              aria-pressed={viewMode === "STORY"}
              className={`px-2.5 py-1 text-[11px] font-medium rounded ${viewMode === "STORY" ? "bg-accent/20 text-accent" : "text-textSecondary hover:text-textPrimary"}`}
            >
              Story
            </button>
            <button
              onClick={() => !lockedMode && setViewMode("EXPLORE")}
              aria-pressed={viewMode === "EXPLORE"}
              className={`px-2.5 py-1 text-[11px] font-medium rounded ${viewMode === "EXPLORE" ? "bg-accent/20 text-accent" : "text-textSecondary hover:text-textPrimary"}`}
            >
              Explore
            </button>
          </div>
          <button
            onClick={() => setCaptureMode((v) => !v)}
            aria-pressed={captureMode}
            className="px-2.5 py-1 text-[11px] font-medium rounded-md border border-border text-textSecondary hover:text-textPrimary"
          >
            {captureMode ? "Exit Capture Mode" : "Capture Mode"}
          </button>

          {devSwitcher ? (
            <div className="flex items-center gap-1 rounded-md border border-border bg-surface/80 px-2 py-1 text-[10.5px]">
              <span className="text-textMuted uppercase tracking-wide text-[9px] mr-1">Fixture</span>
              {(viewMode === "STORY" ? FIXTURES : EXPLORE_FIXTURES).map((f) => (
                <button
                  key={f.key}
                  onClick={() => (viewMode === "STORY" ? setStoryFixtureKey(f.key) : setExploreFixtureKey(f.key))}
                  className={`px-2 py-1 rounded text-[10.5px] ${
                    (viewMode === "STORY" ? storyFixtureKey : exploreFixtureKey) === f.key
                      ? "bg-accent/20 text-accent border border-accent/40"
                      : "text-textSecondary hover:text-textPrimary"
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
          ) : null}
        </div>
      ) : null}

      <div className="flex-1 min-h-0 p-3">
        <PreviewFrame>
          {viewMode === "STORY" ? (
            storyResult.ok ? (
              <StoryGraph ref={rendererRef} contract={storyResult.contract} captureMode={captureMode} />
            ) : (
              <InvalidContractState result={storyResult} />
            )
          ) : exploreResult.ok ? (
            <ExploreGraph
              ref={rendererRef}
              contract={exploreResult.contract}
              captureMode={captureMode}
              onViewAsStory={handleViewAsStory}
              initialShowStoryOverlay={autoShowStoryOverlay}
            />
          ) : (
            <InvalidExploreContractState result={exploreResult} />
          )}
        </PreviewFrame>
      </div>
    </div>
  );
}

function ExploreHeader({ scope, captureBranding }: { scope: { type: string; id: string; label: string } | null; captureBranding: boolean }) {
  return (
    <header className="flex items-center gap-2 px-5 pt-4 pb-3 border-b border-border">
      {captureBranding ? <span className="text-[11px] font-semibold tracking-widest text-accent uppercase">{brandTokens.name}</span> : null}
      <span className="text-textMuted">/</span>
      <span className="text-[11px] text-textSecondary">Explore</span>
      {scope ? (
        <span className="ml-1 rounded-full border border-border px-2 py-0.5 text-[10px] uppercase tracking-wide text-textSecondary">
          {scope.type}: {scope.label || scope.id}
        </span>
      ) : null}
    </header>
  );
}
