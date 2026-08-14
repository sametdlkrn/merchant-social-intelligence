import type { PositionedNode } from "@/lib/layout";
import { exploreClusteredLayout } from "@/lib/layout/exploreClusteredLayout";
import type { ContextSource } from "./contextSource";
import { CAMERA_REFERENCE_HEIGHT } from "./CameraPlanner";

function boundingBox(positions: PositionedNode[]): { minX: number; maxX: number; minY: number; maxY: number } {
  const xs = positions.map((p) => p.x);
  const ys = positions.map((p) => p.y);
  return { minX: Math.min(...xs), maxX: Math.max(...xs), minY: Math.min(...ys), maxY: Math.max(...ys) };
}

/**
 * Places the real background context network AROUND the story's own
 * layout, in the story's coordinate space (spec section 25-26 — one
 * shared logical/"virtual" canvas the camera moves through, not two
 * disconnected coordinate systems). The context keeps its own internal
 * deterministic Explore layout shape (`exploreClusteredLayout`) — this
 * only rescales/recenters that shape around the story's bounding box, it
 * never repositions individual nodes by any topological relationship to
 * the story (the two fixtures use different id schemes and are NOT
 * claimed to be graph-connected — this is deliberately an ambient
 * "this story lives inside a larger real network" backdrop, not a fake
 * merge).
 */
export function layoutContextAroundStory(ctx: ContextSource, storyPositions: PositionedNode[], aspect: number = 9 / 16): PositionedNode[] {
  if (ctx.nodes.length === 0) return [];
  const raw = exploreClusteredLayout(ctx.nodes, ctx.clusters).positions;
  if (raw.length === 0) return [];

  const rawBox = boundingBox(raw);
  const rawW = Math.max(rawBox.maxX - rawBox.minX, 1);
  const rawH = Math.max(rawBox.maxY - rawBox.minY, 1);
  const rawCenterX = (rawBox.minX + rawBox.maxX) / 2;
  const rawCenterY = (rawBox.minY + rawBox.maxY) / 2;

  const storyBox = storyPositions.length > 0 ? boundingBox(storyPositions) : { minX: 0, maxX: 0, minY: 0, maxY: 0 };
  const storyCenterX = (storyBox.minX + storyBox.maxX) / 2;
  const storyCenterY = (storyBox.minY + storyBox.maxY) / 2;

  // The context ring's target size is anchored to the CAMERA's reference
  // frame itself (spec V8.5 section 5 — graph should fill 60-80% of the
  // frame), not to the story's own layout scale. The story's layout units
  // (from `computeLayout`) have no fixed relationship to the camera's
  // reference space, and the reference frame's WIDTH changes a lot across
  // output aspects (a 16:9 reference frame is ~3x wider than 9:16's at the
  // same REFERENCE_HEIGHT) — anchoring to storyDiag alone produced a
  // context ring sized right for one aspect but far too small for others,
  // forcing the overview "cover" shot to zoom in past the calm-camera
  // ceiling just to fill the frame, which capped occupancy well under
  // target. Sizing the ring directly off the reference frame (scaled by
  // FILL_FRACTION so a modest, non-maxed zoom is enough to cover it)
  // keeps occupancy high and consistent across every format.
  const FILL_FRACTION = 0.94;
  const targetW = CAMERA_REFERENCE_HEIGHT * aspect * FILL_FRACTION;
  const targetH = CAMERA_REFERENCE_HEIGHT * FILL_FRACTION;
  const scaleX = targetW / rawW;
  const scaleY = targetH / rawH;

  return raw.map((p) => ({
    id: p.id,
    x: storyCenterX + (p.x - rawCenterX) * scaleX,
    y: storyCenterY + (p.y - rawCenterY) * scaleY,
  }));
}
