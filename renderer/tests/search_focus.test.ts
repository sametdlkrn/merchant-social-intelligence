import { describe, expect, it } from "vitest";
import { searchNodes } from "@/lib/explore/search";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

describe("test_search_focus", () => {
  const { contract } = exploreFixtureByKey("category")!;

  it("matches by node label substring, case-insensitively", () => {
    const target = contract.nodes[5];
    const results = searchNodes(contract.nodes, contract.clusters, target.label.slice(0, 5).toUpperCase());
    expect(results).toContain(target.id);
  });

  it("matches by merchant domain", () => {
    const withMerchant = contract.nodes.find((n) => n.merchant);
    if (withMerchant) {
      const results = searchNodes(contract.nodes, contract.clusters, withMerchant.merchant!);
      expect(results).toContain(withMerchant.id);
    }
  });

  it("empty query returns no matches (not 'everything')", () => {
    expect(searchNodes(contract.nodes, contract.clusters, "")).toEqual([]);
    expect(searchNodes(contract.nodes, contract.clusters, "   ")).toEqual([]);
  });

  it("a query matching nothing returns an empty array, not an error", () => {
    expect(searchNodes(contract.nodes, contract.clusters, "zzz_no_such_signal_zzz")).toEqual([]);
  });
});
