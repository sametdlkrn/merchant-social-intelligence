/**
 * Story beat animation timing (spec section 24). Centralized so no
 * component hard-codes a duration — tune the story's pace from one place.
 */
export const STORY_TIMING = {
  evidenceRevealMs: 500,
  edgeRevealMs: 500,
  patternRevealMs: 650,
  insightRevealMs: 750,
  beatGapMs: 250,
} as const;

const BEAT_REVEAL_MS: Record<string, number> = {
  CONTEXT_REVEAL: STORY_TIMING.evidenceRevealMs,
  EVIDENCE_REVEAL: STORY_TIMING.evidenceRevealMs,
  CONNECTION_REVEAL: STORY_TIMING.edgeRevealMs,
  PATTERN_FORMATION: STORY_TIMING.patternRevealMs,
  CONTRAST_REVEAL: STORY_TIMING.patternRevealMs,
  INSIGHT_REVEAL: STORY_TIMING.insightRevealMs,
  RECOMMENDATION_REVEAL: STORY_TIMING.insightRevealMs,
  FINAL_SUMMARY: STORY_TIMING.insightRevealMs,
};

export function revealDurationForBeat(beatType: string): number {
  return BEAT_REVEAL_MS[beatType] ?? STORY_TIMING.evidenceRevealMs;
}

/** Total step delay including the gap that follows a beat's reveal. */
export function stepDelayForBeat(beatType: string): number {
  return revealDurationForBeat(beatType) + STORY_TIMING.beatGapMs;
}
