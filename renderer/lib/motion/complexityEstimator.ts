/**
 * Render complexity estimate (spec section 82) — a presentation/perf
 * signal for the dev UI ("this export may be slow"), explicitly NOT a
 * Merchant Intelligence claim about the story itself.
 */
export type RenderComplexity = "LOW" | "MEDIUM" | "HIGH";

export interface ComplexityInput {
  nodeCount: number;
  edgeCount: number;
  durationMs: number;
  resolutionW: number;
  resolutionH: number;
  fps: number;
}

export function estimateRenderComplexity(input: ComplexityInput): RenderComplexity {
  const frameCount = (input.durationMs / 1000) * input.fps;
  const pixelLoad = (input.resolutionW * input.resolutionH) / 1_000_000; // megapixels
  const score = input.nodeCount * 1 + input.edgeCount * 0.5 + frameCount * 0.15 + pixelLoad * 12;

  if (score < 60) return "LOW";
  if (score < 180) return "MEDIUM";
  return "HIGH";
}
