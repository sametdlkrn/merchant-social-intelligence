import { GraphWorkspace } from "@/components/graph/GraphWorkspace";

/** Stable route for visual regression (spec section 64): Category Explore demo. */
export default function Page() {
  return <GraphWorkspace lockedMode="EXPLORE" initialExploreFixtureKey="category" />;
}
