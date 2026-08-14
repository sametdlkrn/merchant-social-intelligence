import { describe, expect, it } from "vitest";
import { fixtureByKey } from "@/lib/fixtures";
import { revealDurationForBeat, stepDelayForBeat, STORY_TIMING } from "@/lib/story/timing";

describe("test_story_beat_order", () => {
  it("keeps beats in ascending `order` as delivered by the backend (frontend never re-sorts by inferred meaning)", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const beats = contract.graph_story.story_beats;
    const orders = beats.map((b) => b.order);
    expect(orders).toEqual([...orders].sort((a, b) => a - b));
  });

  it("every beat's node_ids are a subset of the story path", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const pathSet = new Set(contract.graph_story.story_path);
    for (const beat of contract.graph_story.story_beats) {
      for (const id of beat.node_ids) {
        expect(pathSet.has(id), `${id} from beat ${beat.type} should be on story_path`).toBe(true);
      }
    }
  });

  it("maps known beat types to a configured, non-zero reveal duration", () => {
    expect(revealDurationForBeat("EVIDENCE_REVEAL")).toBe(STORY_TIMING.evidenceRevealMs);
    expect(revealDurationForBeat("INSIGHT_REVEAL")).toBe(STORY_TIMING.insightRevealMs);
    expect(revealDurationForBeat("PATTERN_FORMATION")).toBe(STORY_TIMING.patternRevealMs);
    expect(stepDelayForBeat("EVIDENCE_REVEAL")).toBe(STORY_TIMING.evidenceRevealMs + STORY_TIMING.beatGapMs);
  });

  it("falls back to a sane default duration for an unrecognized beat type instead of throwing", () => {
    expect(() => revealDurationForBeat("SOME_FUTURE_BEAT_TYPE")).not.toThrow();
    expect(revealDurationForBeat("SOME_FUTURE_BEAT_TYPE")).toBeGreaterThan(0);
  });
});
