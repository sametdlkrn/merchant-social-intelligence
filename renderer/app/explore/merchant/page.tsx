import { GraphWorkspace } from "@/components/graph/GraphWorkspace";

/** Stable route for visual regression (spec section 64): Merchant Explore demo. */
export default function Page() {
  return <GraphWorkspace lockedMode="EXPLORE" initialExploreFixtureKey="merchant" />;
}
