import { describe, expect, it } from "vitest";
import { validateRendererContract } from "@/lib/contract/schema";
import { FIXTURES } from "@/lib/fixtures";

describe("test_contract_validation", () => {
  it("accepts every real backend fixture", () => {
    for (const f of FIXTURES) {
      const result = validateRendererContract(f.contract);
      expect(result.ok, `${f.key} should validate`).toBe(true);
    }
  });

  it("rejects a payload missing required fields", () => {
    const result = validateRendererContract({ renderer_contract_version: "1.0" });
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.reason).toBe("SCHEMA_INVALID");
  });

  it("rejects a payload with the wrong type for a known field", () => {
    const broken = { ...FIXTURES[0].contract, story_fingerprint: 12345 };
    const result = validateRendererContract(broken);
    expect(result.ok).toBe(false);
  });
});

describe("test_unsupported_contract_version", () => {
  it("flags a contract on a newer/unknown version distinctly from a shape error", () => {
    const futureContract = { ...FIXTURES[0].contract, renderer_contract_version: "2.0" };
    const result = validateRendererContract(futureContract);
    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.reason).toBe("UNSUPPORTED_VERSION");
      if (result.reason === "UNSUPPORTED_VERSION") expect(result.foundVersion).toBe("2.0");
    }
  });

  it("accepts the currently supported version", () => {
    const result = validateRendererContract(FIXTURES[0].contract);
    expect(result.ok).toBe(true);
  });
});
