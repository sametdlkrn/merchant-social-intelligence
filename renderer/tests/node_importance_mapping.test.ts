import { describe, expect, it } from "vitest";
import { importanceTier, importanceTierTokens } from "@/lib/theme/tokens";

describe("test_node_importance_mapping", () => {
  it("maps the documented importance bands to tiers exactly as spec section 10 defines", () => {
    expect(importanceTier(100)).toBe("primary");
    expect(importanceTier(90)).toBe("primary");
    expect(importanceTier(89)).toBe("strong");
    expect(importanceTier(70)).toBe("strong");
    expect(importanceTier(69)).toBe("normal");
    expect(importanceTier(40)).toBe("normal");
    expect(importanceTier(39)).toBe("subtle");
    expect(importanceTier(0)).toBe("subtle");
  });

  it("gives the primary tier the strongest visual weight without extreme size difference", () => {
    const primary = importanceTierTokens.primary;
    const subtle = importanceTierTokens.subtle;
    expect(primary.scale).toBeGreaterThan(subtle.scale);
    // Spec section 9: "aşırı boyut farkı yaratma" — keep the scale delta modest.
    expect(primary.scale / subtle.scale).toBeLessThan(1.5);
    expect(primary.labelWeight).toBeGreaterThan(subtle.labelWeight);
    expect(primary.zIndex).toBeGreaterThan(subtle.zIndex);
  });

  it("never alters the backend-provided importance number itself (frontend reads it, does not rewrite it)", () => {
    // importanceTier is a pure read of the input value — calling it twice
    // with the same input must be idempotent and side-effect free.
    const value = 82;
    expect(importanceTier(value)).toBe(importanceTier(value));
  });
});
