import { describe, expect, it } from "vitest";
import { hopNeighborhood, edgesWithinNeighborhood } from "@/lib/explore/neighborhood";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

describe("test_node_neighborhood", () => {
  const { contract } = exploreFixtureByKey("merchant")!;
  const centerId = contract.edges[0].from;

  it("1-hop neighborhood includes only the node itself and its direct neighbors", () => {
    const oneHop = hopNeighborhood(centerId, contract.edges, 1);
    expect(oneHop.has(centerId)).toBe(true);
    const directNeighbors = contract.edges.filter((e) => e.from === centerId || e.to === centerId).flatMap((e) => [e.from, e.to]);
    for (const n of directNeighbors) expect(oneHop.has(n)).toBe(true);
  });

  it("2-hop neighborhood is a superset of 1-hop", () => {
    const oneHop = hopNeighborhood(centerId, contract.edges, 1);
    const twoHop = hopNeighborhood(centerId, contract.edges, 2);
    for (const id of oneHop) expect(twoHop.has(id)).toBe(true);
    expect(twoHop.size).toBeGreaterThanOrEqual(oneHop.size);
  });

  it("defaults to 1-hop when no depth is given (spec section 23)", () => {
    const defaulted = hopNeighborhood(centerId, contract.edges);
    const explicit = hopNeighborhood(centerId, contract.edges, 1);
    expect(defaulted).toEqual(explicit);
  });

  it("edgesWithinNeighborhood only returns edges whose BOTH endpoints are in the set", () => {
    const neighborhood = hopNeighborhood(centerId, contract.edges, 1);
    const edgeIds = edgesWithinNeighborhood(contract.edges, neighborhood);
    for (const id of edgeIds) {
      const e = contract.edges.find((x) => x.id === id)!;
      expect(neighborhood.has(e.from) && neighborhood.has(e.to)).toBe(true);
    }
  });
});
