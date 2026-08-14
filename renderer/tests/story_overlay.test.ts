import { describe, expect, it } from "vitest";
import { resolveStoryOverlay, beatsForStoryPath, storyFixtureKeyForNode } from "@/lib/explore/storyOverlay";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

describe("test_story_overlay", () => {
  const { contract } = exploreFixtureByKey("merchant")!;

  it("resolves overlay node/edge ids strictly from the backend-attached story_ref, never inferring a new story", () => {
    const overlay = resolveStoryOverlay(contract.story_ref, contract.edges);
    expect(overlay.nodeIds.size).toBe(contract.story_ref!.story_path.length);
    for (const id of overlay.nodeIds) expect(contract.story_ref!.story_path).toContain(id);
  });

  it("returns empty sets when there is no story_ref", () => {
    const overlay = resolveStoryOverlay(null, contract.edges);
    expect(overlay.nodeIds.size).toBe(0);
    expect(overlay.edgeIds.size).toBe(0);
  });

  it("only includes edges whose both endpoints are on the story path", () => {
    const overlay = resolveStoryOverlay(contract.story_ref, contract.edges);
    for (const id of overlay.edgeIds) {
      const e = contract.edges.find((x) => x.id === id)!;
      expect(overlay.nodeIds.has(e.from) && overlay.nodeIds.has(e.to)).toBe(true);
    }
  });

  it("'View as Story' only offers a fixture key for nodes that are actually on the story path", () => {
    const onPath = contract.story_ref!.story_path[0];
    const offPath = contract.nodes.find((n) => !contract.story_ref!.story_path.includes(n.id))!.id;
    expect(storyFixtureKeyForNode(contract.story_ref, onPath)).toBe(contract.story_ref!.story_fixture_key);
    expect(storyFixtureKeyForNode(contract.story_ref, offPath)).toBeNull();
  });

  it("synthesizes beats in ascending order covering the whole path", () => {
    const beats = beatsForStoryPath(contract.story_ref!.story_path);
    const coveredNodes = beats.flatMap((b) => b.node_ids);
    expect(coveredNodes.sort()).toEqual([...contract.story_ref!.story_path].sort());
    expect(beats.map((b) => b.order)).toEqual([...beats.map((b) => b.order)].sort((a, b) => a - b));
  });
});
