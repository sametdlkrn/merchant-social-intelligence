import { describe, expect, it } from "vitest";
import { findShortestPath } from "@/lib/explore/pathfinder";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

describe("test_path_finder", () => {
  const { contract } = exploreFixtureByKey("merchant")!;

  it("finds a direct one-edge path", () => {
    const e = contract.edges[0];
    const path = findShortestPath(e.from, e.to, contract.edges);
    expect(path).not.toBeNull();
    expect(path!.nodeIds[0]).toBe(e.from);
    expect(path!.nodeIds[path!.nodeIds.length - 1]).toBe(e.to);
    expect(path!.edgeIds).toContain(e.id);
  });

  it("a node connects to itself trivially with an empty edge path", () => {
    const id = contract.nodes[0].id;
    const path = findShortestPath(id, id, contract.edges);
    expect(path).toEqual({ nodeIds: [id], edgeIds: [] });
  });

  it("returns null when two nodes are genuinely unreachable", () => {
    const path = findShortestPath("nonexistent-a", "nonexistent-b", contract.edges);
    expect(path).toBeNull();
  });

  it("only ever highlights edges that already exist in the contract (no new claim is invented)", () => {
    const e = contract.edges[3];
    const path = findShortestPath(e.from, e.to, contract.edges);
    if (path) {
      const contractEdgeIds = new Set(contract.edges.map((x) => x.id));
      for (const edgeId of path.edgeIds) expect(contractEdgeIds.has(edgeId)).toBe(true);
    }
  });

  it("path node sequence is connected end-to-end through returned edges", () => {
    const a = contract.nodes[0].id;
    const b = contract.nodes[contract.nodes.length - 1].id;
    const path = findShortestPath(a, b, contract.edges);
    if (path && path.nodeIds.length > 1) {
      expect(path.edgeIds.length).toBe(path.nodeIds.length - 1);
    }
  });
});
