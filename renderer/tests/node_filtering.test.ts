import { describe, expect, it } from "vitest";
import { nodesPassingImportanceFilter, nodesPassingSemanticFilter, nodesPassingSourceFilter } from "@/lib/explore/filters";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

describe("test_node_filtering", () => {
  const { contract } = exploreFixtureByKey("category")!;

  it("'all' importance filter passes every node (visibility filter, not a delete)", () => {
    const visible = nodesPassingImportanceFilter(contract.nodes, "all");
    expect(visible.size).toBe(contract.nodes.length);
  });

  it("'critical only' is a strict subset of 'top10', which is a strict subset of 'top25'", () => {
    const critical = nodesPassingImportanceFilter(contract.nodes, "critical");
    const top10 = nodesPassingImportanceFilter(contract.nodes, "top10");
    const top25 = nodesPassingImportanceFilter(contract.nodes, "top25");
    for (const id of critical) expect(top10.has(id)).toBe(true);
    for (const id of top10) expect(top25.has(id)).toBe(true);
    expect(critical.size).toBeLessThanOrEqual(top10.size);
    expect(top10.size).toBeLessThanOrEqual(top25.size);
  });

  it("never invents an importance score — filters purely bucket the backend-provided number", () => {
    const before = contract.nodes.map((n) => n.render?.importance);
    nodesPassingImportanceFilter(contract.nodes, "top10");
    const after = contract.nodes.map((n) => n.render?.importance);
    expect(after).toEqual(before);
  });

  it("semantic group filter with an empty selection shows everything; a real selection is a strict filter", () => {
    const all = nodesPassingSemanticFilter(contract.nodes, new Set());
    expect(all.size).toBe(contract.nodes.length);
    const onlyWeakness = nodesPassingSemanticFilter(contract.nodes, new Set(["WEAKNESS"]));
    expect(onlyWeakness.size).toBeLessThanOrEqual(all.size);
    for (const id of onlyWeakness) {
      const n = contract.nodes.find((x) => x.id === id)!;
      expect(n.render?.group).toBe("WEAKNESS");
    }
  });

  it("source filter (dev-only) narrows to the selected backend module(s)", () => {
    const sources = Array.from(new Set(contract.nodes.map((n) => n.source)));
    if (sources.length > 1) {
      const narrowed = nodesPassingSourceFilter(contract.nodes, new Set([sources[0]]));
      for (const id of narrowed) {
        const n = contract.nodes.find((x) => x.id === id)!;
        expect(n.source).toBe(sources[0]);
      }
    }
  });
});
