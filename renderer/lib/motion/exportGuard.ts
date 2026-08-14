/**
 * Export guard (spec sections 70-71). `publishability.label` is a BACKEND
 * claim about whether the story is fit to publish at all — this module
 * only adds a presentation-layer "exportability" gate on top of it. It
 * never recomputes or overrides the backend's publishability judgement.
 */
export interface ExportGuardResult {
  allowed: boolean;
  requiresOverride: boolean;
  severity: "none" | "override" | "dev_override_required";
  reason: string;
}

const AUTO_EXPORTABLE = new Set(["PUBLISHABLE", "HIGH_PRIORITY"]);

export function exportGuard(publishabilityLabel: string, devOverride: boolean): ExportGuardResult {
  if (AUTO_EXPORTABLE.has(publishabilityLabel)) {
    return { allowed: true, requiresOverride: false, severity: "none", reason: `${publishabilityLabel} is exportable by default` };
  }
  if (publishabilityLabel === "LOW_PRIORITY") {
    return {
      allowed: devOverride,
      requiresOverride: true,
      severity: "override",
      reason: devOverride ? "LOW_PRIORITY exported via override" : "LOW_PRIORITY requires an explicit override to export",
    };
  }
  // SKIP or any unknown label — most restrictive path, explicit dev
  // override required (spec: "SKIP için explicit dev override gereksin").
  return {
    allowed: devOverride,
    requiresOverride: true,
    severity: "dev_override_required",
    reason: devOverride
      ? `${publishabilityLabel} exported via EXPLICIT dev override — not production-safe`
      : `${publishabilityLabel} stories are blocked from export without an explicit dev override`,
  };
}
