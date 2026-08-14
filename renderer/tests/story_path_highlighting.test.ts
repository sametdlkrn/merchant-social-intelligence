import { describe, expect, it } from "vitest";
import { rendererContractToFlow } from "@/lib/adapters/rendererContractToFlow";
import { fixtureByKey } from "@/lib/fixtures";

describe("test_story_path_highlighting", () => {
  it("flags every node listed in story_path as onStoryPath", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const { nodes } = rendererContractToFlow(contract);
    for (const id of contract.graph_story.story_path) {
      const n = nodes.find((x) => x.id === id)!;
      expect(n.data.onStoryPath, `${id} should be on story path`).toBe(true);
    }
  });

  it("uses the storyPath edge type only for edges whose endpoints are both on the story path", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const { edges } = rendererContractToFlow(contract);
    const pathSet = new Set(contract.graph_story.story_path);
    for (const e of edges) {
      const bothOnPath = pathSet.has(e.source) && pathSet.has(e.target);
      expect(e.type).toBe(bothOnPath ? "storyPath" : "intelligence");
    }
  });

  it("assigns a stable, order-preserving storyPathOrder to path nodes", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const { nodes } = rendererContractToFlow(contract);
    contract.graph_story.story_path.forEach((id, idx) => {
      const n = nodes.find((x) => x.id === id)!;
      expect(n.data.storyPathOrder).toBe(idx);
    });
  });
});
