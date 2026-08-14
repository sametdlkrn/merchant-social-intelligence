import type { PositionedNode } from "@/lib/layout";
import type { CameraKeyframe } from "./MotionContract";
import { boundingBox, CAMERA_REFERENCE_HEIGHT, CAMERA_SINGLE_NODE_BOX } from "./CameraPlanner";

/**
 * Development-only graph occupancy metric (spec V8.5 sections 5, 23, 37) —
 * what fraction of the OUTPUT FRAME (not just the safe-zone-trimmed
 * usable region) the framed node bounding box actually covers at a given
 * camera keyframe. This is what made the V8 bug visible in the first
 * place: a keyframe's `zoom` alone doesn't tell you whether the graph
 * reads as "dense" or "a speck in a mostly-empty frame."
 */
export function occupancyForKeyframe(keyframe: CameraKeyframe, targetPositions: PositionedNode[], aspect: number): number {
  if (targetPositions.length === 0) return 0;
  const referenceWidth = CAMERA_REFERENCE_HEIGHT * aspect;
  const box = boundingBox(targetPositions);
  const boxW = Math.max(box.maxX - box.minX, CAMERA_SINGLE_NODE_BOX);
  const boxH = Math.max(box.maxY - box.minY, CAMERA_SINGLE_NODE_BOX);
  const coverW = Math.min(1, (boxW * keyframe.zoom) / referenceWidth);
  const coverH = Math.min(1, (boxH * keyframe.zoom) / CAMERA_REFERENCE_HEIGHT);
  return coverW * coverH;
}

/** Peak occupancy across an entire camera plan — the metric the quality
 * guard checks against (spec section 36's `graph_occupancy >= 0.60`). */
export function peakOccupancy(occupancies: number[]): number {
  return occupancies.length > 0 ? Math.max(...occupancies) : 0;
}

/**
 * Picks the position set that matches what a given keyframe actually
 * frames (mirrors `CameraPlanner`'s own "overview shots frame the full
 * network" rule) — ZOOM_OUT/FINAL_OVERVIEW keyframes are planned against
 * story+context together, so occupancy for them must be measured against
 * that same combined set, not just the (often story-only) target ids.
 */
export function positionsForOccupancy(
  keyframe: CameraKeyframe,
  storyPositionById: Map<string, PositionedNode>,
  storyPositions: PositionedNode[],
  contextPositions: PositionedNode[]
): PositionedNode[] {
  if (keyframe.mode === "ZOOM_OUT" || keyframe.mode === "FINAL_OVERVIEW") {
    const combined = [...storyPositions, ...contextPositions];
    return combined.length > 0 ? combined : storyPositions;
  }
  const targets = keyframe.target_node_ids.map((id) => storyPositionById.get(id)).filter((p): p is PositionedNode => !!p);
  return targets.length > 0 ? targets : storyPositions;
}
