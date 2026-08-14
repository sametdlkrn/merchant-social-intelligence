/**
 * Semantic zoom (spec sections 8-9). Four discrete levels, driven by
 * React Flow's viewport zoom — LEVEL is derived with simple threshold
 * buckets so a component only re-renders when the bucket actually
 * changes, not on every intermediate zoom tick (avoids a render storm
 * from a continuously-changing float).
 */
export const ZOOM_LEVELS = {
  OVERVIEW: 0,
  CLUSTER: 1,
  NODE: 2,
  DETAIL: 3,
} as const;

export type ZoomLevel = (typeof ZOOM_LEVELS)[keyof typeof ZOOM_LEVELS];

export const ZOOM_LEVEL_LABEL: Record<ZoomLevel, string> = {
  0: "overview",
  1: "cluster",
  2: "node",
  3: "detail",
};

// Ascending thresholds — a raw React Flow zoom value below the first
// threshold is OVERVIEW, at/above the last is DETAIL.
const THRESHOLDS: [number, ZoomLevel][] = [
  [0, ZOOM_LEVELS.OVERVIEW],
  [0.35, ZOOM_LEVELS.CLUSTER],
  [0.75, ZOOM_LEVELS.NODE],
  [1.15, ZOOM_LEVELS.DETAIL],
];

export function zoomLevelFor(rawZoom: number): ZoomLevel {
  let level: ZoomLevel = ZOOM_LEVELS.OVERVIEW;
  for (const [threshold, mappedLevel] of THRESHOLDS) {
    if (rawZoom >= threshold) level = mappedLevel;
  }
  return level;
}

export interface ZoomLevelDisplayRules {
  showClusterRegions: boolean;
  showIndividualNodes: boolean;
  showFullCard: boolean;
  showLabels: boolean;
}

export function displayRulesForLevel(level: ZoomLevel): ZoomLevelDisplayRules {
  switch (level) {
    case ZOOM_LEVELS.OVERVIEW:
      return { showClusterRegions: true, showIndividualNodes: false, showFullCard: false, showLabels: false };
    case ZOOM_LEVELS.CLUSTER:
      return { showClusterRegions: true, showIndividualNodes: true, showFullCard: false, showLabels: true };
    case ZOOM_LEVELS.NODE:
      return { showClusterRegions: true, showIndividualNodes: true, showFullCard: false, showLabels: true };
    case ZOOM_LEVELS.DETAIL:
    default:
      return { showClusterRegions: false, showIndividualNodes: true, showFullCard: true, showLabels: true };
  }
}
