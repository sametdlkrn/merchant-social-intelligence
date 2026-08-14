import { GraphWorkspace } from "@/components/graph/GraphWorkspace";

/**
 * Default entry point — V7's combined STORY/EXPLORE workspace (spec
 * section 2). Opens on STORY, matching V6's first impression; the
 * Story/Explore toggle and dev fixture switcher are both available from
 * here. The old STORY-only `IntelligenceGraph` entry point still backs
 * the stable `/trust-gap`, `/pattern`, `/contrast`, `/strength` routes
 * unchanged.
 */
export default function Page() {
  return <GraphWorkspace showFixtureSwitcher />;
}
