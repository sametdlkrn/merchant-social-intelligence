import { describe, expect, it } from "vitest";
import { buildMotionTimeline } from "@/lib/motion/TimelineBuilder";
import { fixtureByKey } from "@/lib/fixtures";

describe("test_story_beat_to_timeline", () => {
  const contract = fixtureByKey("trust-gap")!.contract;
  const story = contract.graph_story;
  const timeline = buildMotionTimeline(story.story_beats, story.edges, story.nodes, 7000, {
    showHeadline: true,
    includeOutro: true,
    headlinePresent: !!contract.headline,
  });

  it("every backend story beat maps to at least one timeline event carrying its order", () => {
    for (const beat of story.story_beats) {
      const matched = timeline.some((e) => e.source_beat_order === beat.order);
      expect(matched).toBe(true);
    }
  });

  it("always opens with SCENE_INTRO and never invents a beat before it", () => {
    expect(timeline[0].type).toBe("SCENE_INTRO");
    expect(timeline[0].source_beat_order).toBeNull();
  });

  it("always ends with FINAL_HOLD (optionally followed by SCENE_OUTRO)", () => {
    const last = timeline[timeline.length - 1];
    const secondLast = timeline[timeline.length - 2];
    expect(["FINAL_HOLD", "SCENE_OUTRO"]).toContain(last.type);
    if (last.type === "SCENE_OUTRO") expect(secondLast.type).toBe("FINAL_HOLD");
  });

  it("never fabricates a node id that isn't in the beat/edge data it was given", () => {
    const validIds = new Set(story.nodes.map((n) => n.id));
    for (const event of timeline) {
      for (const id of event.node_ids) expect(validIds.has(id)).toBe(true);
    }
  });

  it("events tile the timeline with no gaps and no overlaps", () => {
    for (let i = 1; i < timeline.length; i++) {
      expect(timeline[i].start_ms).toBe(timeline[i - 1].end_ms);
    }
  });
});
