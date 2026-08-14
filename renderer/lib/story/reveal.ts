import type { GraphEdge, StoryBeat } from "@/lib/contract/types";

/**
 * Pure reveal computation shared by `useStoryPlayback` (STORY, V6) and
 * Explore mode's story overlay playback (V7, spec section 54) — the exact
 * same beat-driven reveal rule powers both, which is what makes "Show
 * Story Path" playback inside a dense Explore network behave identically
 * to STORY mode's own playback. Extracted as a standalone pure function
 * so it's testable without mounting a React hook.
 */
export function computeRevealedNodeIds(beatIndex: number, beats: StoryBeat[]): Set<string> {
  const ids = new Set<string>();
  for (let i = 0; i <= beatIndex && i < beats.length; i++) {
    for (const id of beats[i].node_ids) ids.add(id);
  }
  return ids;
}

/** An edge reveals only once BOTH its endpoints have appeared. */
export function computeRevealedEdgeIds(revealedNodeIds: Set<string>, edges: GraphEdge[]): Set<string> {
  const ids = new Set<string>();
  for (const e of edges) {
    if (revealedNodeIds.has(e.from) && revealedNodeIds.has(e.to)) ids.add(e.id);
  }
  return ids;
}
