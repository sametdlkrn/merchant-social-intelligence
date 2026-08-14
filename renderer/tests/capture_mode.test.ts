import { describe, expect, it } from "vitest";
import { captureModeConfig, CAPTURE_MODE_ON, CAPTURE_MODE_OFF } from "@/lib/explore/captureMode";

describe("test_capture_mode", () => {
  it("capture mode ON hides dev controls, toolbar, and selection borders", () => {
    const config = captureModeConfig(true);
    expect(config).toEqual(CAPTURE_MODE_ON);
    expect(config.hideDevControls).toBe(true);
    expect(config.hideToolbar).toBe(true);
    expect(config.hideSelectionBorders).toBe(true);
  });

  it("capture mode OFF is the normal interactive UI", () => {
    const config = captureModeConfig(false);
    expect(config).toEqual(CAPTURE_MODE_OFF);
    expect(config.hideToolbar).toBe(false);
  });

  it("branding and headline stay visible in BOTH modes (spec section 57 — only chrome/dev controls hide)", () => {
    expect(captureModeConfig(true).showBranding).toBe(true);
    expect(captureModeConfig(false).showBranding).toBe(true);
    expect(captureModeConfig(true).showHeadline).toBe(true);
    expect(captureModeConfig(false).showHeadline).toBe(true);
  });
});
