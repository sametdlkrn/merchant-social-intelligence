import { describe, expect, it } from "vitest";
import { applyClusterCollapse, clusterAggregateId, isClusterAggregateNode } from "@/lib/explore/clusterCollapse";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

describe("test_cluster_collapse", () => {
  const { contract } = exploreFixtureByKey("merchant")!;
  const firstCluster = contract.clusters.find((c) => c.node_ids.length > 1)!;

  it("replaces every member node with exactly one aggregate node flagged visual_only", () => {
    const { nodes } = applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, new Set([firstCluster.id]));
    for (const memberId of firstCluster.node_ids) {
      expect(nodes.some((n) => n.id === memberId)).toBe(false);
    }
    const aggregate = nodes.find((n) => n.id === clusterAggregateId(firstCluster.id));
    expect(aggregate).toBeTruthy();
    expect(aggregate?.render?.visual_only).toBe(true);
    expect(isClusterAggregateNode(aggregate!.id)).toBe(true);
  });

  it("re-points cross-cluster edges at the aggregate node and dedups them", () => {
    const { edges } = applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, new Set([firstCluster.id]));
    const aggId = clusterAggregateId(firstCluster.id);
    const touching = edges.filter((e) => e.from === aggId || e.to === aggId);
    // No duplicate (from,to) pairs among the re-pointed edges.
    const seen = new Set(touching.map((e) => `${e.from}->${e.to}`));
    expect(seen.size).toBe(touching.length);
  });

  it("drops edges that were entirely internal to the collapsed cluster", () => {
    const memberSet = new Set(firstCluster.node_ids);
    const internalEdgeCountBefore = contract.edges.filter((e) => memberSet.has(e.from) && memberSet.has(e.to)).length;
    expect(internalEdgeCountBefore).toBeGreaterThan(0);
    const { edges } = applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, new Set([firstCluster.id]));
    const stillInternal = edges.filter((e) => memberSet.has(e.from) && memberSet.has(e.to));
    expect(stillInternal.length).toBe(0);
  });

  it("is a no-op when no clusters are collapsed", () => {
    const result = applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, new Set());
    expect(result.nodes).toBe(contract.nodes);
    expect(result.edges).toBe(contract.edges);
  });
});
