import { describe, expect, it } from "vitest";
import { sceneStateForTime, isCaptureReady, NOT_READY, interactionsAllowed } from "@/lib/motion/CaptureController";
import type { MotionTimelineEvent } from "@/lib/motion/MotionContract";

const timeline: MotionTimelineEvent[] = [
  { start_ms: 0, end_ms: 500, type: "SCENE_INTRO", node_ids: [], edge_ids: [], source_beat_order: null, intensity: "subtle" },
  { start_ms: 500, end_ms: 3000, type: "EVIDENCE_REVEAL", node_ids: ["a"], edge_ids: [], source_beat_order: 0, intensity: "primary" },
  { start_ms: 3000, end_ms: 4000, type: "FINAL_HOLD", node_ids: [], edge_ids: [], source_beat_order: null, intensity: "subtle" },
  { start_ms: 4000, end_ms: 4600, type: "SCENE_OUTRO", node_ids: [], edge_ids: [], source_beat_order: null, intensity: "subtle" },
];

describe("test_capture_state_machine", () => {
  it("stays PREPARING until readiness is true, regardless of playhead time", () => {
    expect(sceneStateForTime(0, timeline, 4600, false)).toBe("PREPARING");
    expect(sceneStateForTime(2000, timeline, 4600, false)).toBe("PREPARING");
  });

  it("walks IDLE-adjacent PREPARING -> INTRO -> PLAYING -> HOLD -> OUTRO -> COMPLETE as time advances", () => {
    expect(sceneStateForTime(100, timeline, 4600, true)).toBe("INTRO");
    expect(sceneStateForTime(1200, timeline, 4600, true)).toBe("PLAYING");
    expect(sceneStateForTime(3200, timeline, 4600, true)).toBe("HOLD");
    expect(sceneStateForTime(4100, timeline, 4600, true)).toBe("OUTRO");
    expect(sceneStateForTime(4600, timeline, 4600, true)).toBe("COMPLETE");
    expect(sceneStateForTime(9999, timeline, 4600, true)).toBe("COMPLETE");
  });

  it("capture readiness requires ALL three flags — no default-ready shortcut", () => {
    expect(isCaptureReady(NOT_READY)).toBe(false);
    expect(isCaptureReady({ fontsLoaded: true, layoutComputed: true, motionInitialized: false })).toBe(false);
    expect(isCaptureReady({ fontsLoaded: true, layoutComputed: true, motionInitialized: true })).toBe(true);
  });

  it("interactions are disabled precisely while capturing (spec section 67)", () => {
    expect(interactionsAllowed(true)).toBe(false);
    expect(interactionsAllowed(false)).toBe(true);
  });
});
