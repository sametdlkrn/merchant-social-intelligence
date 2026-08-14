import { describe, expect, it } from "vitest";
import { FORMAT_RESOLUTIONS, SAFE_ZONES, DEFAULT_SOCIAL_FORMAT, resolutionFor, safeZoneFor } from "@/lib/motion/formats";

describe("test_format_presets", () => {
  it("supports exactly the four required social formats", () => {
    expect(Object.keys(FORMAT_RESOLUTIONS).sort()).toEqual(["1:1", "16:9", "4:5", "9:16"].sort());
  });

  it("resolves the spec-mandated logical resolutions", () => {
    expect(resolutionFor("9:16")).toEqual({ w: 1080, h: 1920 });
    expect(resolutionFor("4:5")).toEqual({ w: 1080, h: 1350 });
    expect(resolutionFor("1:1")).toEqual({ w: 1080, h: 1080 });
    expect(resolutionFor("16:9")).toEqual({ w: 1920, h: 1080 });
  });

  it("defaults to 9:16", () => {
    expect(DEFAULT_SOCIAL_FORMAT).toBe("9:16");
  });

  it("every format has a matching safe zone entry", () => {
    for (const format of Object.keys(FORMAT_RESOLUTIONS)) {
      expect(SAFE_ZONES[format as keyof typeof SAFE_ZONES]).toBeDefined();
      expect(safeZoneFor(format as keyof typeof SAFE_ZONES)).toBe(SAFE_ZONES[format as keyof typeof SAFE_ZONES]);
    }
  });
});
