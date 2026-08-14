import { describe, expect, it } from "vitest";
import { rendererContractToFlow } from "@/lib/adapters/rendererContractToFlow";
import { fixtureByKey } from "@/lib/fixtures";

describe("test_edge_direction", () => {
  it("maps contract `from` -> React Flow `source` and `to` -> `target`, literally, for every edge", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const { edges } = rendererContractToFlow(contract);
    for (const e of contract.graph_story.edges) {
      const flowEdge = edges.find((x) => x.id === e.id)!;
      expect(flowEdge.source).toBe(e.from);
      expect(flowEdge.target).toBe(e.to);
    }
  });

  it("never swaps direction even when node declaration order differs from edge order (soulfire PATTERN fixture)", () => {
    const { contract } = fixtureByKey("pattern")!;
    const { edges } = rendererContractToFlow(contract);
    const supportsEdge = contract.graph_story.edges.find((e) => e.relation === "SUPPORTS")!;
    const flowEdge = edges.find((e) => e.id === supportsEdge.id)!;
    // The derived/evidence node must be `from`, the pattern/insight node `to` —
    // exactly as the backend declared it, regardless of node array order.
    expect(flowEdge.source).toBe(supportsEdge.from);
    expect(flowEdge.target).toBe(supportsEdge.to);
  });

  it("preserves direction across every fixture's every edge", () => {
    for (const key of ["trust-gap", "pattern", "contrast", "strength-proof"]) {
      const { contract } = fixtureByKey(key)!;
      const { edges } = rendererContractToFlow(contract);
      contract.graph_story.edges.forEach((e) => {
        const flowEdge = edges.find((x) => x.id === e.id);
        expect(flowEdge?.source, `${key}:${e.id} source`).toBe(e.from);
        expect(flowEdge?.target, `${key}:${e.id} target`).toBe(e.to);
      });
    }
  });
});
