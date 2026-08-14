import { describe, expect, it } from "vitest";
import { validateExploreContract } from "@/lib/contract/exploreSchema";
import { EXPLORE_FIXTURES } from "@/lib/fixtures/exploreIndex";

describe("test_explore_contract_validation", () => {
  it("accepts every real Explore fixture (merchant/category/dense)", () => {
    for (const f of EXPLORE_FIXTURES) {
      const result = validateExploreContract(f.contract);
      expect(result.ok, `${f.key} should validate`).toBe(true);
    }
  });

  it("rejects a payload missing required Explore fields", () => {
    const result = validateExploreContract({ renderer_contract_version: "1.1", view_mode: "EXPLORE" });
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.reason).toBe("SCHEMA_INVALID");
  });

  it("flags an unsupported Explore contract version distinctly from a shape error", () => {
    const bumped = { ...EXPLORE_FIXTURES[0].contract, renderer_contract_version: "2.0" };
    const result = validateExploreContract(bumped);
    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.reason).toBe("UNSUPPORTED_VERSION");
      if (result.reason === "UNSUPPORTED_VERSION") expect(result.foundVersion).toBe("2.0");
    }
  });

  it("never confuses a STORY contract for an Explore contract (view_mode literal mismatch)", () => {
    const storyLike = { ...EXPLORE_FIXTURES[0].contract, view_mode: "STORY" };
    const result = validateExploreContract(storyLike);
    expect(result.ok).toBe(false);
  });
});
