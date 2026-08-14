import { describe, expect, it } from "vitest";
import { freezeLayout, positionsForRender, LAYOUT_UNFROZEN } from "@/lib/motion/CaptureController";
import type { PositionedNode } from "@/lib/layout";

function makeLive(): PositionedNode[] {
  return [
    { id: "a", x: 10, y: 10 },
    { id: "b", x: 20, y: 20 },
  ];
}

describe("test_layout_freeze", () => {
  it("unfrozen state always reflects live positions", () => {
    const live = makeLive();
    expect(positionsForRender(LAYOUT_UNFROZEN, live)).toBe(live);
  });

  it("freezing snapshots positions — later mutation of the live array does not affect the frozen snapshot", () => {
    const live = makeLive();
    const frozen = freezeLayout(live);
    live[0].x = 999; // mutate the "live" layout after freezing
    const rendered = positionsForRender(frozen, live);
    expect(rendered[0].x).toBe(10);
    expect(rendered).not.toBe(live);
  });

  it("once frozen, a completely different live layout is ignored during render", () => {
    const live = makeLive();
    const frozen = freezeLayout(live);
    const differentLiveLayout: PositionedNode[] = [{ id: "a", x: -500, y: -500 }];
    const rendered = positionsForRender(frozen, differentLiveLayout);
    expect(rendered).toEqual(frozen.positions);
    expect(rendered.find((p) => p.id === "a")?.x).toBe(10);
  });
});
