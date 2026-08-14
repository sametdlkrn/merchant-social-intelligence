import type { ExploreCluster, ExploreNode } from "@/lib/contract/exploreTypes";

/**
 * Graph search (spec section 21). Matches on label / source /
 * semantic_type / cluster label / merchant / domain-looking id — a plain
 * substring match over fields already in the contract, no inference.
 */
export function searchNodes(nodes: ExploreNode[], clusters: ExploreCluster[], query: string): string[] {
  const q = query.trim().toLowerCase();
  if (!q) return [];
  const clusterLabelById = new Map(clusters.map((c) => [c.id, c.label.toLowerCase()]));

  return nodes
    .filter((n) => {
      const haystacks = [
        n.label,
        n.source,
        n.semantic_type,
        n.merchant ?? "",
        n.cluster_id ? clusterLabelById.get(n.cluster_id) ?? "" : "",
      ];
      return haystacks.some((h) => h.toLowerCase().includes(q));
    })
    .map((n) => n.id);
}
