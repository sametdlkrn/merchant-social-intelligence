import { describe, expect, it } from "vitest";
import { edgesPassingDensityFilter } from "@/lib/explore/filters";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

describe("test_edge_density_filter", () => {
  const { contract } = exploreFixtureByKey("category")!;

  it("ALL returns every edge unfiltered", () => {
    const result = edgesPassingDensityFilter(contract.edges, "ALL", new Set());
    expect(result.length).toBe(contract.edges.length);
  });

  it("IMPORTANT is a subset of ALL, filtered purely on backend edge.render.importance", () => {
    const important = edgesPassingDensityFilter(contract.edges, "IMPORTANT", new Set());
    expect(important.length).toBeLessThanOrEqual(contract.edges.length);
    for (const e of important) expect(e.render?.importance ?? 100).toBeGreaterThanOrEqual(50);
  });

  it("STORY_RELEVANT returns exactly the edges in the provided story-path edge id set", () => {
    const storyIds = new Set([contract.edges[0].id, contract.edges[2].id]);
    const result = edgesPassingDensityFilter(contract.edges, "STORY_RELEVANT", storyIds);
    expect(result.map((e) => e.id).sort()).toEqual(Array.from(storyIds).sort());
  });

  it("default filter (IMPORTANT) never returns more edges than ALL", () => {
    const all = edgesPassingDensityFilter(contract.edges, "ALL", new Set());
    const important = edgesPassingDensityFilter(contract.edges, "IMPORTANT", new Set());
    expect(important.length).toBeLessThanOrEqual(all.length);
  });
});
