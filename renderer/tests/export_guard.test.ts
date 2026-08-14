import { describe, expect, it } from "vitest";
import { exportGuard } from "@/lib/motion/exportGuard";

describe("test_export_guard", () => {
  it("PUBLISHABLE and HIGH_PRIORITY export by default, no override needed", () => {
    expect(exportGuard("PUBLISHABLE", false).allowed).toBe(true);
    expect(exportGuard("HIGH_PRIORITY", false).allowed).toBe(true);
    expect(exportGuard("PUBLISHABLE", false).requiresOverride).toBe(false);
  });

  it("LOW_PRIORITY is blocked without an override and allowed with one", () => {
    expect(exportGuard("LOW_PRIORITY", false).allowed).toBe(false);
    expect(exportGuard("LOW_PRIORITY", true).allowed).toBe(true);
    expect(exportGuard("LOW_PRIORITY", false).requiresOverride).toBe(true);
  });

  it("SKIP requires an EXPLICIT dev override, more restrictive than LOW_PRIORITY", () => {
    const withoutOverride = exportGuard("SKIP", false);
    expect(withoutOverride.allowed).toBe(false);
    expect(withoutOverride.severity).toBe("dev_override_required");
    const withOverride = exportGuard("SKIP", true);
    expect(withOverride.allowed).toBe(true);
  });

  it("an unknown/unrecognized publishability label is treated at least as restrictively as SKIP", () => {
    const result = exportGuard("SOME_FUTURE_LABEL", false);
    expect(result.allowed).toBe(false);
    expect(result.severity).toBe("dev_override_required");
  });
});
