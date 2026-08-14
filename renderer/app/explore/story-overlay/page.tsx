import { GraphWorkspace } from "@/components/graph/GraphWorkspace";

/** Stable route for visual regression (spec section 64): Explore mode with "Show Story Path" pre-enabled — the strongest V6/V7 bridge (spec section 53). */
export default function Page() {
  return <GraphWorkspace lockedMode="EXPLORE" initialExploreFixtureKey="merchant" autoShowStoryOverlay />;
}
