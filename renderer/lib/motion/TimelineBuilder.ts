import type { GraphEdge, GraphNode, StoryBeat, StoryBeatType } from "@/lib/contract/types";
import type { MotionEventType, MotionTimelineEvent } from "./MotionContract";

/**
 * Story beat -> motion event type mapping (spec section 10). Every backend
 * beat type maps to an EXISTING motion event type — this table is the only
 * place that mapping lives, so it can't drift between TimelineBuilder call
 * sites.
 */
const BEAT_MOTION_MAP: Record<string, MotionEventType> = {
  CONTEXT_REVEAL: "NODE_REVEAL",
  EVIDENCE_REVEAL: "EVIDENCE_REVEAL",
  CONNECTION_REVEAL: "EDGE_REVEAL",
  PATTERN_FORMATION: "PATTERN_FORMATION",
  CONTRAST_REVEAL: "CONTRAST_REVEAL",
  INSIGHT_REVEAL: "INSIGHT_REVEAL",
  RECOMMENDATION_REVEAL: "RECOMMENDATION_REVEAL",
  FINAL_SUMMARY: "INSIGHT_REVEAL",
};

/** Relative pacing weight per motion event type — used to proportion the
 * time budget left after intro/hold/outro are reserved. Not a duration in
 * itself; see `buildMotionTimeline`. */
const EVENT_WEIGHT: Partial<Record<MotionEventType, number>> = {
  NODE_REVEAL: 1,
  EVIDENCE_REVEAL: 1.2,
  EDGE_REVEAL: 0.8,
  PATTERN_FORMATION: 1.4,
  CONTRAST_REVEAL: 1.4,
  INSIGHT_REVEAL: 1.6,
  RECOMMENDATION_REVEAL: 1.4,
  HEADLINE_REVEAL: 1.0,
};

function motionEventTypeForBeat(beatType: StoryBeatType | string): MotionEventType {
  return BEAT_MOTION_MAP[beatType] ?? "NODE_REVEAL";
}

function intensityFor(nodeIds: string[], nodesById: Map<string, GraphNode>): "primary" | "medium" | "subtle" {
  let maxImportance = 0;
  for (const id of nodeIds) {
    const importance = nodesById.get(id)?.render?.importance ?? 0;
    if (importance > maxImportance) maxImportance = importance;
  }
  if (maxImportance >= 80) return "primary";
  if (maxImportance >= 50) return "medium";
  return "subtle";
}

export interface BuildTimelineOptions {
  showHeadline: boolean;
  includeOutro: boolean;
  headlinePresent: boolean;
}

/**
 * Deterministically converts a backend `story_beats` array into a motion
 * timeline (spec sections 8-10). Pure function: same beats/edges/nodes/
 * duration/options -> byte-identical timeline every call (spec section 47,
 * "Deterministic Playback" — no `Math.random()`/`Date.now()` used).
 */
export function buildMotionTimeline(
  beats: StoryBeat[],
  edges: GraphEdge[],
  nodes: GraphNode[],
  durationMs: number,
  options: BuildTimelineOptions
): MotionTimelineEvent[] {
  const nodesById = new Map(nodes.map((n) => [n.id, n]));
  const events: MotionTimelineEvent[] = [];

  // Entry/exit shots are deliberately generous (spec V8.5 section 10 —
  // "ilk 1-2 saniye wider intelligence-network overview") rather than the
  // old ~0.4-0.9s sliver that made the opening/closing overview shots
  // imperceptible.
  const introMs = clamp(Math.round(durationMs * 0.18), 1400, 2400);
  const outroMs = options.includeOutro ? clamp(Math.round(durationMs * 0.1), 700, 1500) : 0;
  const holdMs = clamp(Math.round(durationMs * 0.2), 1600, 3000);
  const headlineReserved = options.showHeadline && options.headlinePresent ? 1 : 0;

  // First pass: figure out which beats introduce new edges, to know the
  // full weighted event list before allocating time.
  type PlannedEvent = { type: MotionEventType; nodeIds: string[]; edgeIds: string[]; beatOrder: number | null };
  const planned: PlannedEvent[] = [];
  const revealedNodes = new Set<string>();
  const revealedEdges = new Set<string>();

  for (const beat of beats) {
    const prevRevealedNodes = new Set(revealedNodes);
    for (const id of beat.node_ids) revealedNodes.add(id);

    const newEdges = edges.filter(
      (e) => revealedNodes.has(e.from) && revealedNodes.has(e.to) && !revealedEdges.has(e.id)
    );
    // Only treat as a distinct "edge preparation" beat when it connects
    // something already on screen to something new in this beat (spec
    // section 10's "EVIDENCE_REVEAL -> camera move + node reveal + edge
    // preparation" shape) — i.e. not the very first beat's self-contained
    // reveal with no prior context.
    const bridgingEdges = newEdges.filter((e) => prevRevealedNodes.has(e.from) || prevRevealedNodes.has(e.to));
    if (bridgingEdges.length > 0 && planned.length > 0) {
      planned.push({ type: "EDGE_REVEAL", nodeIds: [], edgeIds: bridgingEdges.map((e) => e.id), beatOrder: null });
      for (const e of bridgingEdges) revealedEdges.add(e.id);
    }

    const remainingNewEdges = newEdges.filter((e) => !revealedEdges.has(e.id));
    for (const e of remainingNewEdges) revealedEdges.add(e.id);

    planned.push({
      type: motionEventTypeForBeat(beat.type),
      nodeIds: beat.node_ids,
      edgeIds: remainingNewEdges.map((e) => e.id),
      beatOrder: beat.order,
    });
  }

  if (headlineReserved) {
    planned.push({ type: "HEADLINE_REVEAL", nodeIds: [], edgeIds: [], beatOrder: null });
  }

  const totalWeight = planned.reduce((sum, p) => sum + (EVENT_WEIGHT[p.type] ?? 1), 0) || 1;
  const budget = Math.max(durationMs - introMs - outroMs - holdMs, 0);

  let t = 0;
  events.push({ start_ms: 0, end_ms: introMs, type: "SCENE_INTRO", node_ids: [], edge_ids: [], source_beat_order: null, intensity: "subtle" });
  t = introMs;

  for (const p of planned) {
    const weight = EVENT_WEIGHT[p.type] ?? 1;
    const dur = Math.max(Math.round((budget * weight) / totalWeight), 150);
    events.push({
      start_ms: t,
      end_ms: t + dur,
      type: p.type,
      node_ids: p.nodeIds,
      edge_ids: p.edgeIds,
      source_beat_order: p.beatOrder,
      intensity: p.type === "HEADLINE_REVEAL" || p.type === "EDGE_REVEAL" ? "medium" : intensityFor(p.nodeIds, nodesById),
    });
    t += dur;
  }

  events.push({ start_ms: t, end_ms: t + holdMs, type: "FINAL_HOLD", node_ids: [], edge_ids: [], source_beat_order: null, intensity: "subtle" });
  t += holdMs;

  if (outroMs) {
    events.push({ start_ms: t, end_ms: t + outroMs, type: "SCENE_OUTRO", node_ids: [], edge_ids: [], source_beat_order: null, intensity: "subtle" });
    t += outroMs;
  }

  return events;
}

function clamp(v: number, min: number, max: number): number {
  return Math.min(Math.max(v, min), max);
}
