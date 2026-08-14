import trustGap from "./trust-gap.json";
import pattern from "./pattern.json";
import contrast from "./contrast.json";
import strengthProof from "./strength-proof.json";
import observationOnly from "./observation-only.json";
import type { RendererContract } from "@/lib/contract/types";

export interface FixtureEntry {
  key: string;
  label: string;
  contract: RendererContract;
}

/**
 * Regression fixtures generated straight from the backend V5 pipeline
 * (isolated per-store history — see V6 report). These are real pipeline
 * output, not hand-authored JSON, so they double as the frontend's
 * contract regression fixtures (spec section 35-37).
 */
export const FIXTURES: FixtureEntry[] = [
  { key: "trust-gap", label: "Dromedairy — TRUST_GAP", contract: trustGap as RendererContract },
  { key: "pattern", label: "Soulfire — PATTERN", contract: pattern as RendererContract },
  { key: "contrast", label: "Luxeboutique — CONTRAST", contract: contrast as RendererContract },
  { key: "strength-proof", label: "High Trust — STRENGTH_PROOF", contract: strengthProof as RendererContract },
  { key: "observation-only", label: "Storefrontnorth — OBSERVATION_ONLY", contract: observationOnly as RendererContract },
];

export function fixtureByKey(key: string): FixtureEntry | undefined {
  return FIXTURES.find((f) => f.key === key);
}
