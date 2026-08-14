import { GraphWorkspace } from "@/components/graph/GraphWorkspace";

/** Stable route for visual regression (spec section 64): 200-node/500-edge DEMO_ONLY performance fixture. */
export default function Page() {
  return <GraphWorkspace lockedMode="EXPLORE" initialExploreFixtureKey="dense" />;
}
