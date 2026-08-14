import merchant from "./explore/merchant.json";
import category from "./explore/category.json";
import dense from "./explore/dense.json";
import type { ExploreContract } from "@/lib/contract/exploreTypes";

export interface ExploreFixtureEntry {
  key: string;
  label: string;
  contract: ExploreContract;
}

/**
 * Explore-mode fixtures (V7 spec sections 3-4, 32, 39-40, 65-66). No real
 * backend Explore endpoint exists yet, so every one of these is a
 * development fixture — `merchant` and `category` compose real V6 STORY
 * fixture data plus clearly-synthetic supporting signal nodes for the
 * fuller network feel; `dense` is a fully synthetic, explicitly
 * DEMO_ONLY performance-benchmark fixture (see spec sections 38-39, 61).
 * None of these are ever mixed with production intelligence output.
 */
export const EXPLORE_FIXTURES: ExploreFixtureEntry[] = [
  { key: "merchant", label: "Merchant Explore — soulfireclothing.com", contract: merchant as ExploreContract },
  { key: "category", label: "Category Explore — Apparel", contract: category as ExploreContract },
  { key: "dense", label: "High-Density Demo (DEMO_ONLY)", contract: dense as ExploreContract },
];

export function exploreFixtureByKey(key: string): ExploreFixtureEntry | undefined {
  return EXPLORE_FIXTURES.find((f) => f.key === key);
}
