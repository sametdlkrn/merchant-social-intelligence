import { describe, expect, it } from "vitest";
import { layeredLayout } from "@/lib/layout/layeredLayout";
import { computeLayout } from "@/lib/layout";
import { fixtureByKey } from "@/lib/fixtures";

describe("test_layout_depth_mapping", () => {
  it("places nodes at increasing X as backend render.depth increases (LR direction)", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const positions = layeredLayout(contract.graph_story.nodes, "compact", "LR");
    const byId = new Map(positions.map((p) => [p.id, p]));

    for (const node of contract.graph_story.nodes) {
      const other = contract.graph_story.nodes.find((n) => (n.render?.depth ?? 0) > (node.render?.depth ?? 0));
      if (!other) continue;
      const a = byId.get(node.id)!;
      const b = byId.get(other.id)!;
      expect(b.x).toBeGreaterThan(a.x);
    }
  });

  it("never produces two nodes at the exact same coordinate (no overlap) for a real fixture", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const positions = computeLayout(contract.graph_story.nodes, contract.graph_story.clusters, contract.graph_story.layout_hint);
    const seen = new Set<string>();
    for (const p of positions) {
      const key = `${p.x},${p.y}`;
      expect(seen.has(key), `duplicate position ${key}`).toBe(false);
      seen.add(key);
    }
  });

  it("respects layout_hint.mode when dispatching (radial mode centers the highest-importance node at origin)", () => {
    const { contract } = fixtureByKey("trust-gap")!;
    const radialHint = { mode: "radial", direction: "LR", density: "compact" };
    const positions = computeLayout(contract.graph_story.nodes, contract.graph_story.clusters, radialHint);
    const topNode = contract.graph_story.nodes.slice().sort((a, b) => (b.render?.importance ?? 0) - (a.render?.importance ?? 0))[0];
    const topPos = positions.find((p) => p.id === topNode.id)!;
    expect(topPos.x).toBe(0);
    expect(topPos.y).toBe(0);
  });
});
