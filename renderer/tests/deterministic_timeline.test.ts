import { describe, expect, it } from "vitest";
import { buildMotionContract } from "@/lib/motion/MotionEngine";
import { fixtureByKey } from "@/lib/fixtures";

describe("test_deterministic_timeline", () => {
  const contract = fixtureByKey("pattern")!.contract;

  it("the same story + same preset produces byte-identical timeline and camera plan across repeated calls (spec 47)", () => {
    const a = buildMotionContract(contract, { format: "9:16", motionPreset: "ANALYTICAL" });
    const b = buildMotionContract(contract, { format: "9:16", motionPreset: "ANALYTICAL" });
    expect(JSON.stringify(a.timeline)).toBe(JSON.stringify(b.timeline));
    expect(JSON.stringify(a.camera_plan)).toBe(JSON.stringify(b.camera_plan));
    expect(a.duration_ms).toBe(b.duration_ms);
  });

  it("is stable across many repeated builds, not just two (no hidden randomness)", () => {
    const builds = Array.from({ length: 10 }, () => buildMotionContract(contract, { format: "1:1", motionPreset: "DENSE_INTELLIGENCE" }));
    const serialized = builds.map((m) => JSON.stringify({ timeline: m.timeline, camera_plan: m.camera_plan }));
    expect(new Set(serialized).size).toBe(1);
  });

  it("different presets/formats are allowed to differ from each other, but each is internally deterministic", () => {
    const calm = buildMotionContract(contract, { format: "9:16", motionPreset: "CALM" });
    const dense = buildMotionContract(contract, { format: "9:16", motionPreset: "DENSE_INTELLIGENCE" });
    // Backgrounds differ by preset default — that's expected, not randomness.
    expect(calm.background_mode).not.toBe(dense.background_mode);
    const calmAgain = buildMotionContract(contract, { format: "9:16", motionPreset: "CALM" });
    expect(JSON.stringify(calm)).toBe(JSON.stringify(calmAgain));
  });
});
