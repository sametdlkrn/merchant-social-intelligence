import { describe, expect, it } from "vitest";
import { fixtureByKey } from "@/lib/fixtures";
import { rendererContractToFlow } from "@/lib/adapters/rendererContractToFlow";
import { validateRendererContract } from "@/lib/contract/schema";

describe("test_empty_state", () => {
  it("the observation-only fixture validates but has zero graph nodes/edges", () => {
    const { contract } = fixtureByKey("observation-only")!;
    const result = validateRendererContract(contract);
    expect(result.ok).toBe(true);
    expect(contract.graph_story.nodes).toHaveLength(0);
    expect(contract.graph_story.edges).toHaveLength(0);
    expect(contract.story_state).toBe("OBSERVATION_ONLY");
  });

  it("the adapter produces an empty (not crashing, not fabricated) flow graph for an empty story", () => {
    const { contract } = fixtureByKey("observation-only")!;
    const { nodes, edges } = rendererContractToFlow(contract);
    expect(nodes).toHaveLength(0);
    expect(edges).toHaveLength(0);
  });

  it("headline/hook are null when there's no story — the UI must not paper over that with placeholder copy", () => {
    const { contract } = fixtureByKey("observation-only")!;
    expect(contract.headline).toBeNull();
    expect(contract.hook).toBeNull();
  });
});
