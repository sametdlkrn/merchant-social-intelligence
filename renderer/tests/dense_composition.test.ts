import { describe, expect, it } from "vitest";
import { buildMotionContractFull } from "@/lib/motion/MotionEngine";
import { fixtureByKey } from "@/lib/fixtures";
import { findRealContextForStore } from "@/lib/motion/contextSource";
import { occupancyForKeyframe, peakOccupancy, positionsForOccupancy } from "@/lib/motion/occupancy";
import { countMeaningfulCameraTransitions } from "@/lib/motion/CameraPlanner";
import { runCaptureQualityGuard } from "@/lib/motion/qualityGuard";
import { MIN_SOCIAL_DURATION_MS, durationForBeatCount } from "@/lib/motion/duration";

describe("test_dense_composition (V8.5 regression)", () => {
  it("default duration is never below the production minimum (spec V8.5 section 3)", () => {
    for (const beatCount of [1, 2, 3, 4, 5, 8]) {
      expect(durationForBeatCount(beatCount)).toBeGreaterThanOrEqual(MIN_SOCIAL_DURATION_MS);
    }
  });

  it("short_preview is the ONLY way below the minimum, and it is explicit opt-in", () => {
    const normal = durationForBeatCount(2);
    const preview = durationForBeatCount(2, undefined, { shortPreview: true });
    expect(normal).toBeGreaterThanOrEqual(MIN_SOCIAL_DURATION_MS);
    expect(preview).toBeLessThan(MIN_SOCIAL_DURATION_MS);
  });

  it("default export fps is 30, never a debug-preview 15fps (spec V8.5 section 4)", () => {
    const contract = fixtureByKey("trust-gap")!.contract;
    const { motion } = buildMotionContractFull(contract, { format: "9:16" });
    expect(motion.capture.fps).toBe(30);
  });

  it("finds REAL background context for a store that has an Explore fixture — never fabricates one", () => {
    const soulfireContext = findRealContextForStore("soulfireclothing.com", 40);
    expect(soulfireContext).not.toBeNull();
    expect(soulfireContext!.nodes.length).toBeGreaterThan(10);
    expect(soulfireContext!.sourceFixture).toBe("merchant");

    const dromedairyContext = findRealContextForStore("dromedairy.us", 40);
    expect(dromedairyContext).not.toBeNull();
    expect(dromedairyContext!.sourceFixture).toBe("category");

    // A store with no matching Explore fixture returns null (spec section 7 —
    // DENSITY_INSUFFICIENT, never a fabricated fallback graph).
    expect(findRealContextForStore("totally-unknown-store.example", 40)).toBeNull();
  });

  it("DENSE_RESEARCH preset pulls in real background context nodes for a matched store", () => {
    const contract = fixtureByKey("pattern")!.contract; // store = soulfireclothing.com
    const { contextPositions, contextFellBack } = buildMotionContractFull(contract, { format: "9:16", motionPreset: "DENSE_RESEARCH" });
    expect(contextFellBack).toBe(false);
    expect(contextPositions.length).toBeGreaterThan(0);
  });

  it("MINIMAL density mode shows no background context, even for a matched store", () => {
    const contract = fixtureByKey("pattern")!.contract;
    const { contextPositions } = buildMotionContractFull(contract, { format: "9:16", densityMode: "MINIMAL" });
    expect(contextPositions.length).toBe(0);
  });

  it("peak graph occupancy clears the 60% floor for a normal story+context build (spec V8.5 section 5/36)", () => {
    const contract = fixtureByKey("pattern")!.contract;
    const { motion, storyPositions, contextPositions } = buildMotionContractFull(contract, { format: "9:16", motionPreset: "DENSE_RESEARCH" });
    const aspect = motion.capture.resolution_w / motion.capture.resolution_h;
    const positionById = new Map(storyPositions.map((p) => [p.id, p]));
    const occupancies = motion.camera_plan.map((kf) => occupancyForKeyframe(kf, positionsForOccupancy(kf, positionById, storyPositions, contextPositions), aspect));
    expect(peakOccupancy(occupancies)).toBeGreaterThanOrEqual(0.6);
  });

  it("produces at least the preset's minimum meaningful camera transitions (spec V8.5 section 12)", () => {
    const contract = fixtureByKey("trust-gap")!.contract;
    const { motion } = buildMotionContractFull(contract, { format: "9:16", motionPreset: "DENSE_RESEARCH" });
    expect(countMeaningfulCameraTransitions(motion.camera_plan)).toBeGreaterThanOrEqual(2);
  });

  it("a production build passes the capture quality guard end to end", () => {
    const contract = fixtureByKey("trust-gap")!.contract;
    const { motion, storyPositions, contextPositions } = buildMotionContractFull(contract, { format: "9:16", motionPreset: "DENSE_RESEARCH" });
    const aspect = motion.capture.resolution_w / motion.capture.resolution_h;
    const positionById = new Map(storyPositions.map((p) => [p.id, p]));
    const occupancies = motion.camera_plan.map((kf) => occupancyForKeyframe(kf, positionsForOccupancy(kf, positionById, storyPositions, contextPositions), aspect));
    const result = runCaptureQualityGuard({
      durationMs: motion.duration_ms,
      fps: motion.capture.fps,
      graphOccupancy: peakOccupancy(occupancies),
      hasStoryPath: contract.graph_story.story_path.length > 0,
      cameraKeyframeCount: countMeaningfulCameraTransitions(motion.camera_plan),
      isShortPreview: false,
    });
    expect(result.ok).toBe(true);
    expect(result.issues).toEqual([]);
  });

  it("the quality guard correctly FAILS a short-preview-shaped build when not flagged as a preview", () => {
    const result = runCaptureQualityGuard({
      durationMs: 5000,
      fps: 15,
      graphOccupancy: 0.3,
      hasStoryPath: true,
      cameraKeyframeCount: 1,
      isShortPreview: false,
    });
    expect(result.ok).toBe(false);
    expect(result.issues.length).toBeGreaterThanOrEqual(4);
  });
});
