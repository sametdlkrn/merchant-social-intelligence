import { describe, expect, it } from "vitest";
import { validateMotionContract } from "@/lib/motion/motionSchema";
import { buildMotionContract } from "@/lib/motion/MotionEngine";
import { fixtureByKey } from "@/lib/fixtures";
import { MOTION_CONTRACT_VERSION } from "@/lib/motion/MotionContract";

describe("test_motion_contract_validation", () => {
  const contract = fixtureByKey("trust-gap")!.contract;
  const motion = buildMotionContract(contract, { format: "9:16" });

  it("a MotionEngine-built contract validates successfully", () => {
    const result = validateMotionContract(motion);
    expect(result.ok).toBe(true);
  });

  it("rejects a schema-invalid payload distinctly from a version mismatch", () => {
    const result = validateMotionContract({ not: "a motion contract" });
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.reason).toBe("SCHEMA_INVALID");
  });

  it("rejects an unsupported motion_contract_version distinctly from a shape error", () => {
    const bad = { ...motion, motion_contract_version: "9.9" };
    const result = validateMotionContract(bad);
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.reason).toBe("UNSUPPORTED_VERSION");
  });

  it("carries the current motion contract version", () => {
    expect(motion.motion_contract_version).toBe(MOTION_CONTRACT_VERSION);
  });

  it("never invents a story_id — it's the source contract's own fingerprint/store", () => {
    expect(motion.story_id).toBe(contract.story_fingerprint || contract.store);
  });
});
