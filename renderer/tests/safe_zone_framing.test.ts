import { describe, expect, it } from "vitest";
import { buildMotionTimeline } from "@/lib/motion/TimelineBuilder";
import { planCamera } from "@/lib/motion/CameraPlanner";
import { computeLayout } from "@/lib/layout";
import { fixtureByKey } from "@/lib/fixtures";
import { safeZoneFor } from "@/lib/motion/formats";

describe("test_safe_zone_framing", () => {
  const contract = fixtureByKey("trust-gap")!.contract;
  const story = contract.graph_story;
  const positions = computeLayout(story.nodes, story.clusters, story.layout_hint);
  const timeline = buildMotionTimeline(story.story_beats, story.edges, story.nodes, 7000, {
    showHeadline: true,
    includeOutro: false,
    headlinePresent: true,
  });

  it("a wider safe zone (9:16, more top/bottom padding) never produces a LARGER zoom than a tighter one (16:9) at the SAME aspect", () => {
    const narrowSafe = safeZoneFor("9:16");
    const wideSafe = safeZoneFor("16:9");
    const aspect = 9 / 16;
    const camNarrow = planCamera(timeline, positions, [], story.edges, story.clusters, story.story_path, narrowSafe, aspect);
    const camWide = planCamera(timeline, positions, [], story.edges, story.clusters, story.story_path, wideSafe, aspect);
    // More reserved safe-zone space -> smaller (or equal) usable viewport -> zoom should not increase.
    for (let i = 0; i < camNarrow.length; i++) {
      expect(camNarrow[i].zoom).toBeLessThanOrEqual(camWide[i].zoom + 1e-9);
    }
  });

  it("all four format safe zones stay within [0,1] and leave a usable center region", () => {
    for (const format of ["9:16", "4:5", "1:1", "16:9"] as const) {
      const sz = safeZoneFor(format);
      expect(sz.top + sz.bottom).toBeLessThan(1);
      expect(sz.left + sz.right).toBeLessThan(1);
    }
  });

  it("9:16 reserves the most vertical safe-zone space (platform UI top + caption bottom, spec section 6)", () => {
    const portrait = safeZoneFor("9:16");
    const square = safeZoneFor("1:1");
    expect(portrait.top + portrait.bottom).toBeGreaterThan(square.top + square.bottom);
  });
});
