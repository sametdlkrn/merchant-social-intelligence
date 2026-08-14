import merchantFixtureRaw from "@/lib/fixtures/explore/merchant.json";
import categoryFixtureRaw from "@/lib/fixtures/explore/category.json";
import type { ExploreContract, ExploreCluster, ExploreEdge, ExploreNode } from "@/lib/contract/exploreTypes";

const MERCHANT_FIXTURE = merchantFixtureRaw as unknown as ExploreContract;
const CATEGORY_FIXTURE = categoryFixtureRaw as unknown as ExploreContract;

export interface ContextSource {
  nodes: ExploreNode[];
  edges: ExploreEdge[];
  clusters: ExploreCluster[];
  sourceFixture: "merchant" | "category";
}

/**
 * Real background-network lookup (spec V8.5 sections 6-7, 28-29): the
 * per-story renderer contract only ever contains the story's own 2-4
 * curated nodes — there is no "extra" neighborhood data hiding inside it,
 * which is why V8's LOCAL_NEIGHBORHOOD rendered nothing. This module
 * instead finds the SAME store's real dense graph in the V7 Explore
 * fixtures (`merchant.json` — this exact store's own network — or
 * `category.json` — this store's region within the cross-store pattern
 * network) and uses THAT as the ambient background. Every node/edge
 * returned is real backend/Explore-contract data; nothing is fabricated.
 * Returns null (never a fake fallback graph) when no match exists — the
 * caller is expected to log `DENSITY_INSUFFICIENT` and gracefully render
 * the story alone in that case (spec section 7).
 */
export function findRealContextForStore(store: string, maxContextNodes: number): ContextSource | null {
  if (MERCHANT_FIXTURE.scope.id === store) {
    return capContext(
      { nodes: MERCHANT_FIXTURE.nodes, edges: MERCHANT_FIXTURE.edges, clusters: MERCHANT_FIXTURE.clusters, sourceFixture: "merchant" },
      maxContextNodes
    );
  }

  const merchantNodes = CATEGORY_FIXTURE.nodes.filter((n) => n.merchant === store || n.id === `store:${store}`);
  if (merchantNodes.length === 0) return null;

  // Include directly-connected pattern nodes too (spec section 28 —
  // "connected patterns" is a legitimate priority tier for context, and
  // it's what makes the cross-store network feel real rather than an
  // isolated island).
  const merchantIds = new Set(merchantNodes.map((n) => n.id));
  const patternIds = new Set<string>();
  for (const e of CATEGORY_FIXTURE.edges) {
    if (merchantIds.has(e.from) && !merchantIds.has(e.to)) patternIds.add(e.to);
    if (merchantIds.has(e.to) && !merchantIds.has(e.from)) patternIds.add(e.from);
  }
  const patternNodes = CATEGORY_FIXTURE.nodes.filter((n) => patternIds.has(n.id));

  const allNodes = [...merchantNodes, ...patternNodes];
  const allIds = new Set(allNodes.map((n) => n.id));
  const edges = CATEGORY_FIXTURE.edges.filter((e) => allIds.has(e.from) && allIds.has(e.to));
  const clusterIds = new Set(allNodes.map((n) => n.cluster_id));
  const clusters = CATEGORY_FIXTURE.clusters.filter((c) => clusterIds.has(c.id));

  return capContext({ nodes: allNodes, edges, clusters, sourceFixture: "category" }, maxContextNodes);
}

/** Relevance-ordered cap (spec section 29's "context relevance score",
 * simplified to backend `render.importance` since that's the only
 * visualization-safe signal already present on Explore nodes) — never
 * more than `max` context nodes render, so a large store never blows the
 * capture-safe budget. */
function capContext(ctx: ContextSource, max: number): ContextSource {
  if (ctx.nodes.length <= max) return ctx;
  const sorted = [...ctx.nodes].sort((a, b) => (b.render?.importance ?? 0) - (a.render?.importance ?? 0));
  const kept = new Set(sorted.slice(0, max).map((n) => n.id));
  return {
    ...ctx,
    nodes: ctx.nodes.filter((n) => kept.has(n.id)),
    edges: ctx.edges.filter((e) => kept.has(e.from) && kept.has(e.to)),
  };
}
