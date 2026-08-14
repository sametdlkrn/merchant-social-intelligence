import { describe, expect, it } from "vitest";
import { PLATFORM_PRESETS, platformPreset } from "@/lib/motion/platformPresets";
import { buildMotionContract } from "@/lib/motion/MotionEngine";
import { fixtureByKey } from "@/lib/fixtures";

describe("test_platform_presets", () => {
  it("supports the 5 required platforms", () => {
    expect(Object.keys(PLATFORM_PRESETS).sort()).toEqual(["Instagram", "LinkedIn", "TikTok", "X", "YouTubeShorts"].sort());
  });

  it("each platform preset only sets presentation knobs (format/caption/motion preset/branding) — never content", () => {
    for (const platform of Object.keys(PLATFORM_PRESETS)) {
      const preset = platformPreset(platform as keyof typeof PLATFORM_PRESETS);
      expect(Object.keys(preset).sort()).toEqual(["brandingMode", "captionPlacement", "defaultDurationMs", "format", "motionPreset"].sort());
    }
  });

  it("applying a platform preset's format never changes which story nodes/edges are present (spec 42)", () => {
    const contract = fixtureByKey("trust-gap")!.contract;
    const igMotion = buildMotionContract(contract, { format: platformPreset("Instagram").format });
    const xMotion = buildMotionContract(contract, { format: platformPreset("X").format });
    const igNodeIds = new Set(igMotion.timeline.flatMap((e) => e.node_ids));
    const xNodeIds = new Set(xMotion.timeline.flatMap((e) => e.node_ids));
    expect(igNodeIds).toEqual(xNodeIds);
  });

  it("Instagram/TikTok/YouTubeShorts default to portrait 9:16", () => {
    expect(platformPreset("Instagram").format).toBe("9:16");
    expect(platformPreset("TikTok").format).toBe("9:16");
    expect(platformPreset("YouTubeShorts").format).toBe("9:16");
  });
});
