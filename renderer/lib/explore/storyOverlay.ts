import type { ExploreEdge, ExploreStoryRef } from "@/lib/contract/exploreTypes";
import type { StoryBeat } from "@/lib/contract/types";

export interface StoryOverlayResult {
  nodeIds: Set<string>;
  edgeIds: Set<string>;
}

/**
 * "Show Story Path" (spec sections 53-54) — the strongest link between V6
 * (STORY) and V7 (EXPLORE). This does NOT infer a story from the dense
 * network; it only reads the `story_ref.story_path` the backend already
 * attached to this Explore scope (or, in the fixture-only dev case, the
 * one baked into the fixture) and figures out which of the currently
 * loaded edges connect consecutive path nodes, so the playback controller
 * has something to animate.
 */
export function resolveStoryOverlay(storyRef: ExploreStoryRef | null | undefined, edges: ExploreEdge[]): StoryOverlayResult {
  if (!storyRef || storyRef.story_path.length === 0) {
    return { nodeIds: new Set(), edgeIds: new Set() };
  }
  const pathSet = new Set(storyRef.story_path);
  const edgeIds = new Set(edges.filter((e) => pathSet.has(e.from) && pathSet.has(e.to)).map((e) => e.id));
  return { nodeIds: pathSet, edgeIds };
}

/**
 * Synthesizes playback beats for a story path embedded in an Explore
 * fixture (spec section 54) — all but the last node reveal together as
 * evidence, the last node reveals as the insight, mirroring the shape
 * `app/graph/renderer_metadata.py::build_story_beats` produces on the
 * backend for a simple two-tier story. This is presentation sequencing
 * only, not a new semantic claim.
 */
export function beatsForStoryPath(path: string[]): StoryBeat[] {
  if (path.length === 0) return [];
  if (path.length === 1) return [{ order: 1, type: "INSIGHT_REVEAL", node_ids: path }];
  return [
    { order: 1, type: "EVIDENCE_REVEAL", node_ids: path.slice(0, -1) },
    { order: 2, type: "INSIGHT_REVEAL", node_ids: path.slice(-1) },
  ];
}

/** "View as Story" (spec section 26) — maps a selected node/path back to
 * an existing STORY fixture key, never inventing a new one. */
export function storyFixtureKeyForNode(storyRef: ExploreStoryRef | null | undefined, nodeId: string): string | null {
  if (!storyRef) return null;
  return storyRef.story_path.includes(nodeId) ? storyRef.story_fixture_key : null;
}
