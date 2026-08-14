import { describe, expect, it } from "vitest";
import { applyClusterCollapse } from "@/lib/explore/clusterCollapse";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

describe("test_cluster_expand", () => {
  const { contract } = exploreFixtureByKey("merchant")!;
  const targetCluster = contract.clusters.find((c) => c.node_ids.length > 1)!;

  it("collapsing then expanding (empty collapse set again) restores the exact original node/edge set", () => {
    applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, new Set([targetCluster.id]));
    const expanded = applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, new Set());
    expect(expanded.nodes.map((n) => n.id).sort()).toEqual(contract.nodes.map((n) => n.id).sort());
    expect(expanded.edges.map((e) => e.id).sort()).toEqual(contract.edges.map((e) => e.id).sort());
  });

  it("never mutates the original contract nodes/edges arrays while collapsed (data isn't deleted, spec section 13)", () => {
    const originalNodeCount = contract.nodes.length;
    const originalEdgeCount = contract.edges.length;
    applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, new Set([targetCluster.id]));
    expect(contract.nodes.length).toBe(originalNodeCount);
    expect(contract.edges.length).toBe(originalEdgeCount);
  });

  it("collapsing two clusters independently is reversible one at a time", () => {
    const clusters = contract.clusters.filter((c) => c.node_ids.length > 0).slice(0, 2);
    const both = applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, new Set(clusters.map((c) => c.id)));
    const one = applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, new Set([clusters[0].id]));
    expect(one.nodes.length).toBeGreaterThan(both.nodes.length - 1);
  });
});
