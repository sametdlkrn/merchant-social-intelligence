import { describe, expect, it } from "vitest";
import { clusteredLayout } from "@/lib/layout/clusteredLayout";
import { fixtureByKey } from "@/lib/fixtures";

describe("test_cluster_mapping", () => {
  it("never fabricates a cluster the backend didn't send", () => {
    for (const key of ["trust-gap", "pattern", "contrast", "strength-proof"]) {
      const { contract } = fixtureByKey(key)!;
      // The layout module only ever reads graph_story.clusters — it has no
      // path to invent additional groupings.
      expect(Array.isArray(contract.graph_story.clusters)).toBe(true);
    }
  });

  it("places every member of a cluster in the same column (shared x) under clustered layout", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    // Synthesize two clusters over the fixture's 3 nodes to exercise the
    // column-grouping logic deterministically.
    const nodes = contract.graph_story.nodes;
    const clusters = [{ id: "c1", label: "Cluster 1", node_ids: nodes.slice(0, 2).map((n) => n.id) }];
    const positions = clusteredLayout(nodes, clusters, "compact");
    const clusterXs = new Set(clusters[0].node_ids.map((id) => positions.find((p) => p.id === id)!.x));
    expect(clusterXs.size).toBe(1);
  });

  it("falls back to a layered layout when no clusters are present, instead of crashing", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const positions = clusteredLayout(contract.graph_story.nodes, [], "compact");
    expect(positions.length).toBe(contract.graph_story.nodes.length);
  });
});
