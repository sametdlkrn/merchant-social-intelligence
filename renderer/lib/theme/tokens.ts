/**
 * Central design-token system. No component should hard-code a hex value
 * or a magic spacing/opacity number for graph visuals — everything routes
 * through here so the "dark intelligence canvas" look stays one system.
 */
import type { EmphasisLevel, LayoutDensity, SemanticGroup } from "@/lib/contract/types";

export const canvasTokens = {
  canvas: "#0a0c10",
  canvasDotted: "#151922",
  surface: "#12151b",
  surfaceElevated: "#181c24",
  border: "#262b35",
  borderStrong: "#3a4150",
  textPrimary: "#e7ebf3",
  textSecondary: "#8b93a5",
  textMuted: "#5b6172",
  edgeDefault: "#4a5468",
  edgeMuted: "#2a2f3a",
  edgeStoryPath: "#5fb9ff",
  accent: "#5fb9ff",
};

/** Merchant Intelligence branding — kept as its own layer per spec section 52. */
export const brandTokens = {
  name: "Merchant Intelligence",
  shortName: "MI",
  accent: "#5fb9ff",
  logoSlot: null as string | null,
};

interface SemanticGroupToken {
  label: string;
  accent: string;
  accentSoft: string;
  border: string;
}

/**
 * One accent per backend `render.group` value. These are visual tokens
 * only — the backend never sends color, the frontend never sends group
 * inference back. Distinctions are also carried by shape/label (see node
 * components), never by color alone (accessibility, spec section 50).
 */
export const semanticGroupTokens: Record<SemanticGroup, SemanticGroupToken> = {
  STORE: { label: "Store", accent: "#8b93a5", accentSoft: "rgba(139,147,165,0.14)", border: "#3a4150" },
  OBSERVATION: { label: "Observation", accent: "#7a8bb0", accentSoft: "rgba(122,139,176,0.14)", border: "#3a4155" },
  EVIDENCE: { label: "Evidence", accent: "#5fb9ff", accentSoft: "rgba(95,185,255,0.12)", border: "#2c4a63" },
  STRENGTH: { label: "Strength", accent: "#4fd3a0", accentSoft: "rgba(79,211,160,0.13)", border: "#245a46" },
  WEAKNESS: { label: "Weakness", accent: "#f0885f", accentSoft: "rgba(240,136,95,0.13)", border: "#5c3a2a" },
  PATTERN: { label: "Pattern", accent: "#c99bff", accentSoft: "rgba(201,155,255,0.13)", border: "#4a3a63" },
  RISK: { label: "Risk", accent: "#f2617a", accentSoft: "rgba(242,97,122,0.14)", border: "#5c2a37" },
  OPPORTUNITY: { label: "Opportunity", accent: "#e8c15c", accentSoft: "rgba(232,193,92,0.14)", border: "#5c4f26" },
  RECOMMENDATION: { label: "Recommendation", accent: "#5fd0e0", accentSoft: "rgba(95,208,224,0.13)", border: "#255057" },
  CONTEXT: { label: "Context", accent: "#6b7285", accentSoft: "rgba(107,114,133,0.10)", border: "#333947" },
};

export type ImportanceTier = "primary" | "strong" | "normal" | "subtle";

/** Backend `render.importance` (0-100) -> visual tier (spec section 10). */
export function importanceTier(importance: number): ImportanceTier {
  if (importance >= 90) return "primary";
  if (importance >= 70) return "strong";
  if (importance >= 40) return "normal";
  return "subtle";
}

export const importanceTierTokens: Record<
  ImportanceTier,
  { scale: number; borderWidth: number; opacity: number; labelWeight: number; zIndex: number }
> = {
  primary: { scale: 1.08, borderWidth: 2, opacity: 1, labelWeight: 700, zIndex: 40 },
  strong: { scale: 1.0, borderWidth: 1.5, opacity: 0.96, labelWeight: 650, zIndex: 30 },
  normal: { scale: 0.94, borderWidth: 1, opacity: 0.88, labelWeight: 550, zIndex: 20 },
  subtle: { scale: 0.86, borderWidth: 1, opacity: 0.72, labelWeight: 450, zIndex: 10 },
};

export const emphasisOpacity: Record<EmphasisLevel, number> = {
  high: 1,
  normal: 0.82,
  low: 0.55,
};

/** layout_hint.density -> spacing/card-size multipliers (spec section 33). */
export const densityTokens: Record<LayoutDensity | string, { nodeGapX: number; nodeGapY: number; cardScale: number }> = {
  compact: { nodeGapX: 220, nodeGapY: 96, cardScale: 0.92 },
  normal: { nodeGapX: 260, nodeGapY: 116, cardScale: 1.0 },
  dense: { nodeGapX: 190, nodeGapY: 78, cardScale: 0.85 },
};

export function densityFor(density: string): { nodeGapX: number; nodeGapY: number; cardScale: number } {
  return densityTokens[density] ?? densityTokens.normal;
}

/** Relation -> line-style token (spec section 18). Never rely on color alone. */
export type EdgeVisualStyle = {
  strokeWidth: number;
  dashArray?: string;
  label: boolean;
};

const RELATION_STYLES: Record<string, EdgeVisualStyle> = {
  SUPPORTS: { strokeWidth: 1.6, label: false },
  CONTRASTS_WITH: { strokeWidth: 2.2, dashArray: "2 4", label: true },
  INDICATES: { strokeWidth: 1.4, dashArray: "6 3", label: true },
  RECOMMENDS: { strokeWidth: 1.8, label: true },
  REQUIRES_ACTION: { strokeWidth: 1.8, dashArray: "1 3", label: true },
  MAY_CAUSE: { strokeWidth: 1.4, dashArray: "5 4", label: true },
  WEAKENS: { strokeWidth: 1.6, dashArray: "3 3", label: false },
  STRENGTHENS: { strokeWidth: 1.6, label: false },
  BELONGS_TO: { strokeWidth: 1.2, dashArray: "1 2", label: false },
  HAS: { strokeWidth: 1.2, label: false },
  USES: { strokeWidth: 1.2, dashArray: "4 2", label: false },
  EVIDENCED_BY: { strokeWidth: 1.4, dashArray: "6 3", label: false },
  RELATED_TO: { strokeWidth: 1, dashArray: "1 4", label: false },
};

export function edgeStyleFor(relation: string): EdgeVisualStyle {
  return RELATION_STYLES[relation] ?? { strokeWidth: 1.2, label: false };
}
