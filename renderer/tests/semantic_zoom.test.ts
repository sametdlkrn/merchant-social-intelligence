import { describe, expect, it } from "vitest";
import { ZOOM_LEVELS, zoomLevelFor, displayRulesForLevel } from "@/lib/explore/semanticZoom";

describe("test_semantic_zoom", () => {
  it("maps raw React Flow zoom values to exactly 4 discrete levels", () => {
    expect(zoomLevelFor(0)).toBe(ZOOM_LEVELS.OVERVIEW);
    expect(zoomLevelFor(0.34)).toBe(ZOOM_LEVELS.OVERVIEW);
    expect(zoomLevelFor(0.35)).toBe(ZOOM_LEVELS.CLUSTER);
    expect(zoomLevelFor(0.74)).toBe(ZOOM_LEVELS.CLUSTER);
    expect(zoomLevelFor(0.75)).toBe(ZOOM_LEVELS.NODE);
    expect(zoomLevelFor(1.14)).toBe(ZOOM_LEVELS.NODE);
    expect(zoomLevelFor(1.15)).toBe(ZOOM_LEVELS.DETAIL);
    expect(zoomLevelFor(2)).toBe(ZOOM_LEVELS.DETAIL);
  });

  it("is a pure function of the zoom value — same input always yields the same level", () => {
    for (const z of [0.1, 0.5, 0.9, 1.3]) {
      expect(zoomLevelFor(z)).toBe(zoomLevelFor(z));
    }
  });

  it("overview level hides individual nodes and shows only cluster regions (progressive disclosure, spec section 8)", () => {
    const rules = displayRulesForLevel(ZOOM_LEVELS.OVERVIEW);
    expect(rules.showClusterRegions).toBe(true);
    expect(rules.showIndividualNodes).toBe(false);
    expect(rules.showFullCard).toBe(false);
  });

  it("detail level shows the full card and drops cluster regions", () => {
    const rules = displayRulesForLevel(ZOOM_LEVELS.DETAIL);
    expect(rules.showFullCard).toBe(true);
    expect(rules.showClusterRegions).toBe(false);
  });
});
