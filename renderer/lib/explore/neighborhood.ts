import type { ExploreEdge } from "@/lib/contract/exploreTypes";

/**
 * Focus mode neighborhood (spec sections 22-23). Pure BFS over the
 * contract's own edges — undirected for "who is connected", since focus
 * is a visualization operation, not a new semantic claim. Depth defaults
 * to 1-hop.
 */
export function hopNeighborhood(nodeId: string, edges: ExploreEdge[], hops = 1): Set<string> {
  const adjacency = new Map<string, Set<string>>();
  for (const e of edges) {
    if (!adjacency.has(e.from)) adjacency.set(e.from, new Set());
    if (!adjacency.has(e.to)) adjacency.set(e.to, new Set());
    adjacency.get(e.from)!.add(e.to);
    adjacency.get(e.to)!.add(e.from);
  }

  const visited = new Set<string>([nodeId]);
  let frontier = new Set<string>([nodeId]);
  for (let depth = 0; depth < hops; depth++) {
    const next = new Set<string>();
    for (const id of frontier) {
      for (const neighbor of adjacency.get(id) ?? []) {
        if (!visited.has(neighbor)) {
          visited.add(neighbor);
          next.add(neighbor);
        }
      }
    }
    frontier = next;
    if (frontier.size === 0) break;
  }
  return visited;
}

/** Edges where BOTH endpoints are within the focused neighborhood. */
export function edgesWithinNeighborhood(edges: ExploreEdge[], neighborhood: Set<string>): string[] {
  return edges.filter((e) => neighborhood.has(e.from) && neighborhood.has(e.to)).map((e) => e.id);
}
