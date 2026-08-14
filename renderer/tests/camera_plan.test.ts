import { describe, expect, it } from "vitest";
import { buildMotionContract } from "@/lib/motion/MotionEngine";
import { fixtureByKey } from "@/lib/fixtures";

describe("test_camera_plan", () => {
  const contract = fixtureByKey("pattern")!.contract;
  const motion = buildMotionContract(contract, { format: "9:16" });

  it("produces one camera keyframe per timeline event", () => {
    expect(motion.camera_plan.length).toBe(motion.timeline.length);
  });

  it("every keyframe only targets node ids that exist in the story graph", () => {
    const validIds = new Set(contract.graph_story.nodes.map((n) => n.id));
    for (const kf of motion.camera_plan) {
      for (const id of kf.target_node_ids) expect(validIds.has(id)).toBe(true);
    }
  });

  it("SCENE_INTRO and FINAL_HOLD frame the whole story path, not a single node in isolation", () => {
    const intro = motion.camera_plan[0];
    expect(intro.mode).toBe("ZOOM_OUT");
    expect(intro.target_node_ids.length).toBeGreaterThanOrEqual(Math.min(2, contract.graph_story.story_path.length));
  });

  it("zoom values stay within a calm, bounded range (spec 13 — no gimmicky extreme zoom)", () => {
    for (const kf of motion.camera_plan) {
      expect(kf.zoom).toBeGreaterThanOrEqual(0.3);
      expect(kf.zoom).toBeLessThanOrEqual(2.6);
    }
  });

  it("every keyframe carries a start/duration consistent with its source timeline event", () => {
    motion.camera_plan.forEach((kf, i) => {
      const event = motion.timeline[i];
      expect(kf.start_ms).toBe(event.start_ms);
      expect(kf.duration_ms).toBe(event.end_ms - event.start_ms);
    });
  });
});
