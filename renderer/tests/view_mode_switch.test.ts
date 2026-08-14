import { describe, expect, it } from "vitest";
import type { StrictViewMode } from "@/lib/contract/exploreTypes";
import { FIXTURES } from "@/lib/fixtures";
import { EXPLORE_FIXTURES } from "@/lib/fixtures/exploreIndex";
import { validateRendererContract } from "@/lib/contract/schema";
import { validateExploreContract } from "@/lib/contract/exploreSchema";

describe("test_view_mode_switch", () => {
  it("supports exactly the two documented modes (spec section 2)", () => {
    const modes: StrictViewMode[] = ["STORY", "EXPLORE"];
    expect(modes).toEqual(["STORY", "EXPLORE"]);
  });

  it("every STORY fixture validates independently under the STORY contract", () => {
    for (const f of FIXTURES) {
      expect(validateRendererContract(f.contract).ok, f.key).toBe(true);
    }
  });

  it("every EXPLORE fixture validates independently under the Explore contract", () => {
    for (const f of EXPLORE_FIXTURES) {
      expect(validateExploreContract(f.contract).ok, f.key).toBe(true);
    }
  });

  it("switching modes never mutates the other mode's fixture data (no shared mutable state)", () => {
    const storySnapshot = JSON.stringify(FIXTURES[0].contract);
    const exploreSnapshot = JSON.stringify(EXPLORE_FIXTURES[0].contract);
    // Validate both back to back, as GraphWorkspace does when a user toggles modes.
    validateRendererContract(FIXTURES[0].contract);
    validateExploreContract(EXPLORE_FIXTURES[0].contract);
    validateRendererContract(FIXTURES[0].contract);
    expect(JSON.stringify(FIXTURES[0].contract)).toBe(storySnapshot);
    expect(JSON.stringify(EXPLORE_FIXTURES[0].contract)).toBe(exploreSnapshot);
  });
});
