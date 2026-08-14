import { describe, expect, it } from "vitest";
import { rendererContractToFlow } from "@/lib/adapters/rendererContractToFlow";
import { FIXTURES, fixtureByKey } from "@/lib/fixtures";

describe("test_renderer_adapter", () => {
  it("produces one React Flow node per contract node, with a group-derived type", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const { nodes } = rendererContractToFlow(contract);
    expect(nodes).toHaveLength(contract.graph_story.nodes.length);
    const weakness = nodes.find((n) => n.id === "weak_trust_layer");
    expect(weakness?.type).toBe("weakness");
  });

  it("produces one React Flow edge per contract edge, preserving ids", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const { edges } = rendererContractToFlow(contract);
    expect(edges).toHaveLength(contract.graph_story.edges.length);
    expect(edges.map((e) => e.id).sort()).toEqual(contract.graph_story.edges.map((e) => e.id).sort());
  });

  it("never invents a node/edge that isn't in the contract (no decoration)", () => {
    for (const f of FIXTURES) {
      const { nodes, edges } = rendererContractToFlow(f.contract);
      expect(nodes.length).toBe(f.contract.graph_story.nodes.length);
      expect(edges.length).toBe(f.contract.graph_story.edges.length);
    }
  });
});
