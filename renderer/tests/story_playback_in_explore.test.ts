import { describe, expect, it } from "vitest";
import { beatsForStoryPath } from "@/lib/explore/storyOverlay";
import { computeRevealedEdgeIds, computeRevealedNodeIds } from "@/lib/story/reveal";
import { exploreFixtureByKey } from "@/lib/fixtures/exploreIndex";

describe("test_story_playback_in_explore", () => {
  const { contract } = exploreFixtureByKey("merchant")!;
  const beats = beatsForStoryPath(contract.story_ref!.story_path);

  it("beat -1 (nothing played yet) reveals no nodes", () => {
    expect(computeRevealedNodeIds(-1, beats).size).toBe(0);
  });

  it("advancing beat by beat cumulatively reveals more of the story path — same reveal rule V6 uses", () => {
    const afterBeat0 = computeRevealedNodeIds(0, beats);
    const afterBeat1 = computeRevealedNodeIds(1, beats);
    for (const id of afterBeat0) expect(afterBeat1.has(id)).toBe(true);
    expect(afterBeat1.size).toBeGreaterThanOrEqual(afterBeat0.size);
  });

  it("the final beat reveals the entire story path — matches what the default (non-playing) view shows", () => {
    const fullyRevealed = computeRevealedNodeIds(beats.length - 1, beats);
    expect(fullyRevealed).toEqual(new Set(contract.story_ref!.story_path));
  });

  it("an edge only reveals once both endpoints are revealed, inside a dense Explore edge set (not just the story subgraph)", () => {
    const partialNodes = computeRevealedNodeIds(0, beats);
    const revealedEdges = computeRevealedEdgeIds(partialNodes, contract.edges);
    for (const id of revealedEdges) {
      const e = contract.edges.find((x) => x.id === id)!;
      expect(partialNodes.has(e.from) && partialNodes.has(e.to)).toBe(true);
    }
    // Some edges in this dense merchant graph touch nodes outside the
    // story path entirely — those must never appear as "revealed".
    const outsidePath = contract.edges.filter((e) => !contract.story_ref!.story_path.includes(e.from));
    expect(outsidePath.length).toBeGreaterThan(0);
  });
});
