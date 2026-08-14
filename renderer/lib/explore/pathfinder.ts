import type { ExploreEdge } from "@/lib/contract/exploreTypes";

export interface PathResult {
  nodeIds: string[];
  edgeIds: string[];
}

/**
 * Path finder (spec sections 24-25): shortest DIRECTED path first (BFS
 * following `from` -> `to` only), falling back to an undirected search if
 * no directed path exists so "Find Connection" still returns something
 * useful for two nodes that are only reachable "backwards". This is a
 * pure graph-traversal visualization operation — it never asserts a new
 * semantic relationship, only highlights edges that already exist in the
 * contract.
 */
export function findShortestPath(fromId: string, toId: string, edges: ExploreEdge[]): PathResult | null {
  const directed = bfs(fromId, toId, edges, false);
  if (directed) return directed;
  return bfs(fromId, toId, edges, true);
}

function bfs(fromId: string, toId: string, edges: ExploreEdge[], undirected: boolean): PathResult | null {
  if (fromId === toId) return { nodeIds: [fromId], edgeIds: [] };

  const outgoing = new Map<string, { to: string; edgeId: string }[]>();
  for (const e of edges) {
    if (!outgoing.has(e.from)) outgoing.set(e.from, []);
    outgoing.get(e.from)!.push({ to: e.to, edgeId: e.id });
    if (undirected) {
      if (!outgoing.has(e.to)) outgoing.set(e.to, []);
      outgoing.get(e.to)!.push({ to: e.from, edgeId: e.id });
    }
  }

  const cameFrom = new Map<string, { via: string; edgeId: string }>();
  const visited = new Set<string>([fromId]);
  const queue: string[] = [fromId];

  while (queue.length > 0) {
    const current = queue.shift()!;
    if (current === toId) break;
    for (const { to, edgeId } of outgoing.get(current) ?? []) {
      if (visited.has(to)) continue;
      visited.add(to);
      cameFrom.set(to, { via: current, edgeId });
      queue.push(to);
    }
  }

  if (!visited.has(toId)) return null;

  const nodeIds: string[] = [toId];
  const edgeIds: string[] = [];
  let cursor = toId;
  while (cursor !== fromId) {
    const step = cameFrom.get(cursor);
    if (!step) return null;
    nodeIds.unshift(step.via);
    edgeIds.unshift(step.edgeId);
    cursor = step.via;
  }
  return { nodeIds, edgeIds };
}
