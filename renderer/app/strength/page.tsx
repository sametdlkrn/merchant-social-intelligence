import { IntelligenceGraph } from "@/components/graph/IntelligenceGraph";
import { fixtureByKey } from "@/lib/fixtures";

/** Stable route for visual regression (spec section 54). Fixed fixture, no switcher. */
export default function Page() {
  const fixture = fixtureByKey("strength-proof")!;
  return <IntelligenceGraph raw={fixture.contract} />;
}
