import type { GraphEdge, GraphCluster } from "@/lib/contract/types";
import type { PositionedNode } from "@/lib/layout";
import type { CameraKeyframe, CameraMode, Easing, MotionTimelineEvent, SafeZone } from "./MotionContract";

/** Reference camera-space HEIGHT — width is derived per-call from the
 * target format's aspect ratio (spec V8.5 section 4/24: the old fixed
 * 1000x1000 square reference was the root cause of the huge empty
 * letterboxing in 9:16 — a square "window" centered in a tall frame only
 * ever fills the width, leaving the top/bottom mostly blank). */
const REFERENCE_HEIGHT = 1000;
const MIN_ZOOM = 0.3;
const MAX_ZOOM = 2.6;
const SINGLE_NODE_BOX = 160; // assumed footprint of a single node card for framing purposes
/** How tightly a target's bounding box fills the usable (safe-zone-
 * trimmed) frame. Higher = less padding = larger on-screen graph
 * occupancy (spec V8.5 section 5: target 70-80%, minimum 60%). */
const FIT_PADDING_FACTOR = 0.82;
/** Padding factor used for "cover" fits (wide overview shots) — cover
 * mode is explicitly allowed to bleed content past the frame edges (spec
 * V8.5 section 26/34's "virtual canvas" — camera is a window moving
 * through a larger network), so it can push slightly past a "contain"
 * shot's padding. Kept modest — the real fix for occupancy is the
 * context layout matching the output aspect ratio (see contextLayout.ts),
 * not an oversized zoom ceiling, so the camera still stays within the
 * shared MAX_ZOOM "calm camera" bound (spec section 13). */
const COVER_FIT_PADDING_FACTOR = 1.08;

export const CAMERA_REFERENCE_HEIGHT = REFERENCE_HEIGHT;
export const CAMERA_SINGLE_NODE_BOX = SINGLE_NODE_BOX;

export function boundingBox(positions: PositionedNode[]): { minX: number; maxX: number; minY: number; maxY: number } {
  const xs = positions.map((p) => p.x);
  const ys = positions.map((p) => p.y);
  return { minX: Math.min(...xs), maxX: Math.max(...xs), minY: Math.min(...ys), maxY: Math.max(...ys) };
}

/**
 * Computes a zoom/center that fits `positions` inside a reference camera
 * space shaped like the OUTPUT format (spec V8.5 section 4/24 fix) minus
 * the safe-zone bands. Pure math over layout coordinates — deterministic,
 * unit-testable, no DOM access.
 */
function fitFraming(positions: PositionedNode[], safeZone: SafeZone, aspect: number, mode: "contain" | "cover" = "contain"): { x: number; y: number; zoom: number } {
  if (positions.length === 0) return { x: 0, y: 0, zoom: 1 };

  const referenceWidth = REFERENCE_HEIGHT * aspect;
  const usableW = referenceWidth * (1 - safeZone.left - safeZone.right);
  const usableH = REFERENCE_HEIGHT * (1 - safeZone.top - safeZone.bottom);

  const box = boundingBox(positions);
  const boxW = Math.max(box.maxX - box.minX, SINGLE_NODE_BOX);
  const boxH = Math.max(box.maxY - box.minY, SINGLE_NODE_BOX);

  const centerX = (box.minX + box.maxX) / 2;
  const centerY = (box.minY + box.maxY) / 2;

  // "contain" (default) fits the whole box inside the usable frame — used
  // for tight single-node/cluster shots where nothing should be cropped.
  // "cover" fills the usable frame on BOTH axes even if that means the
  // box's far edges bleed past the frame (spec V8.5 section 26/34 — the
  // virtual canvas is wider than the output window; the camera moves
  // through it rather than shrinking the whole network to fit inside a
  // single frame). Overview/wide network shots use "cover" so the dense
  // background network reads as filling the frame instead of floating in
  // empty space.
  const fitRatio = mode === "cover" ? Math.max(usableW / boxW, usableH / boxH) : Math.min(usableW / boxW, usableH / boxH);
  const paddingFactor = mode === "cover" ? COVER_FIT_PADDING_FACTOR : FIT_PADDING_FACTOR;
  const zoom = clamp(fitRatio * paddingFactor, MIN_ZOOM, MAX_ZOOM);

  return { x: centerX, y: centerY, zoom };
}

function clamp(v: number, min: number, max: number): number {
  return Math.min(Math.max(v, min), max);
}

const EASING_BY_MODE: Record<CameraMode, Easing> = {
  FIT_NODES: "easeInOut",
  FOCUS_NODE: "easeOut",
  FOCUS_CLUSTER: "easeInOut",
  PAN_PATH: "easeInOut",
  ZOOM_OUT: "easeInOut",
  FINAL_OVERVIEW: "easeInOut",
};

function modeFor(event: MotionTimelineEvent, nodeCount: number, isCluster: boolean): CameraMode {
  switch (event.type) {
    case "SCENE_INTRO":
      return "ZOOM_OUT";
    case "EDGE_REVEAL":
      return "PAN_PATH";
    case "PATTERN_FORMATION":
    case "CONTRAST_REVEAL":
      return isCluster ? "FOCUS_CLUSTER" : "FIT_NODES";
    case "FINAL_HOLD":
    case "SCENE_OUTRO":
      return "FINAL_OVERVIEW";
    default:
      return nodeCount <= 1 ? "FOCUS_NODE" : "FIT_NODES";
  }
}

/**
 * Builds a deterministic camera plan (spec sections 11-16, V8.5 sections
 * 4-13) from a motion timeline + the SAME deterministic layout coordinates
 * the renderer itself uses. `contextPositions` (the real background
 * network, spec V8.5 section 6) is included in the wide OVERVIEW/
 * FINAL_OVERVIEW shots so the opening/closing frames read as "dense
 * intelligence network," not just the 2-3 story nodes — this is the
 * "Entry Shot" (spec section 10) and camera sequence (spec section 11)
 * fix.
 */
export function planCamera(
  timeline: MotionTimelineEvent[],
  storyPositions: PositionedNode[],
  contextPositions: PositionedNode[],
  edges: GraphEdge[],
  clusters: GraphCluster[],
  storyPathNodeIds: string[],
  safeZone: SafeZone,
  aspect: number
): CameraKeyframe[] {
  const positionById = new Map(storyPositions.map((p) => [p.id, p]));
  const nodeToCluster = new Map<string, string>();
  for (const c of clusters) for (const id of c.node_ids) nodeToCluster.set(id, c.id);

  const allStoryPositions = storyPathNodeIds.map((id) => positionById.get(id)).filter((p): p is PositionedNode => !!p);
  const overviewPositions = [...allStoryPositions, ...contextPositions];

  return timeline.map((event): CameraKeyframe => {
    let targetIds: string[] = event.node_ids;

    if (event.type === "EDGE_REVEAL" && event.edge_ids.length > 0) {
      const endpointIds = new Set<string>();
      for (const edgeId of event.edge_ids) {
        const edge = edges.find((e) => e.id === edgeId);
        if (edge) {
          endpointIds.add(edge.from);
          endpointIds.add(edge.to);
        }
      }
      targetIds = Array.from(endpointIds);
    }

    const isOverviewShot = event.type === "SCENE_INTRO" || event.type === "FINAL_HOLD" || event.type === "SCENE_OUTRO";
    if (isOverviewShot) targetIds = storyPathNodeIds;

    const targetPositions = targetIds.length > 0 ? targetIds.map((id) => positionById.get(id)).filter((p): p is PositionedNode => !!p) : allStoryPositions;

    const isCluster = targetIds.length > 1 && targetIds.every((id) => nodeToCluster.get(id) === nodeToCluster.get(targetIds[0]));
    const mode = modeFor(event, targetIds.length, isCluster);

    // Overview shots frame the FULL network (story + real background
    // context) — this is the "wide intelligence-network overview" entry/
    // exit shot (spec V8.5 sections 10-11), not a tight fit on 2-3 nodes.
    const framingSource = isOverviewShot && overviewPositions.length > 0 ? overviewPositions : targetPositions.length > 0 ? targetPositions : allStoryPositions;
    const framing = fitFraming(framingSource, safeZone, aspect, isOverviewShot ? "cover" : "contain");
    const zoom = mode === "ZOOM_OUT" || mode === "FINAL_OVERVIEW" ? clamp(framing.zoom, MIN_ZOOM, MAX_ZOOM) : framing.zoom;

    return {
      mode,
      target_node_ids: targetIds,
      zoom,
      x: framing.x,
      y: framing.y,
      start_ms: event.start_ms,
      duration_ms: event.end_ms - event.start_ms,
      easing: EASING_BY_MODE[mode],
    };
  });
}

/**
 * How many camera keyframes represent an actual, perceptible move (spec
 * V8.5 section 12 — "at least 2 meaningful transitions", not just N
 * numerically-distinct-but-visually-identical keyframes). Two keyframes
 * only count as separate transitions if their center or zoom differs
 * beyond a small deterministic threshold.
 */
export function countMeaningfulCameraTransitions(cameraPlan: CameraKeyframe[]): number {
  if (cameraPlan.length === 0) return 0;
  let transitions = 1;
  for (let i = 1; i < cameraPlan.length; i++) {
    const a = cameraPlan[i - 1];
    const b = cameraPlan[i];
    const centerDelta = Math.hypot(b.x - a.x, b.y - a.y);
    const zoomDelta = Math.abs(b.zoom - a.zoom);
    if (centerDelta > 40 || zoomDelta > 0.15) transitions++;
  }
  return transitions;
}
