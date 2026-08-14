import { describe, expect, it } from "vitest";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";
import { validateExploreContract } from "@/lib/contract/exploreSchema";
import { exploreContractToFlow } from "@/lib/adapters/exploreContractToFlow";

describe("test_high_density_fixture", () => {
  const { contract } = exploreFixtureByKey("dense")!;

  it("meets the V7 MVP performance-benchmark size floor (spec sections 39, 41, 63: >=150 nodes / >=400 edges)", () => {
    expect(contract.nodes.length).toBeGreaterThanOrEqual(150);
    expect(contract.edges.length).toBeGreaterThanOrEqual(400);
  });

  it("is explicitly and unambiguously labeled as a development-only fixture, never mistakable for production intelligence", () => {
    expect(contract.scope.label).toMatch(/DEMO_ONLY/);
    expect(contract.scope.type).toBe("global");
    for (const n of contract.nodes) {
      expect(n.source).toBe("fixture:dense_demo");
      expect(n.label).toMatch(/DEMO_ONLY/);
    }
  });

  it("validates against the Explore contract schema despite its size", () => {
    expect(validateExploreContract(contract).ok).toBe(true);
  });

  it("the adapter converts the full high-density fixture without dropping or fabricating nodes/edges", () => {
    const { nodes, edges } = exploreContractToFlow(contract.nodes, contract.edges, contract.clusters);
    expect(nodes.length).toBe(contract.nodes.length);
    expect(edges.length).toBe(contract.edges.length);
  });

  it("every edge references node ids that actually exist in the fixture (internally consistent)", () => {
    const ids = new Set(contract.nodes.map((n) => n.id));
    for (const e of contract.edges) {
      expect(ids.has(e.from)).toBe(true);
      expect(ids.has(e.to)).toBe(true);
    }
  });
});
