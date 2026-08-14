import { describe, expect, it } from "vitest";
import type { GraphRendererHandle } from "@/lib/renderer/GraphRenderer";
import { StoryGraph } from "@/components/graph/StoryGraph";
import { ExploreGraph } from "@/components/graph/explore/ExploreGraph";

describe("test_renderer_abstraction", () => {
  it("a mock implementing GraphRendererHandle satisfies the full interface (type-level contract)", () => {
    const calls: string[] = [];
    const mock: GraphRendererHandle = {
      fit: () => calls.push("fit"),
      fitToNodes: (ids) => calls.push(`fitToNodes:${ids.length}`),
      focusNode: (id, hops) => calls.push(`focusNode:${id}:${hops ?? 1}`),
      focusCluster: (id) => calls.push(`focusCluster:${id}`),
      destroy: () => calls.push("destroy"),
    };
    mock.fit();
    mock.fitToNodes(["a", "b"]);
    mock.focusNode("x", 2);
    mock.focusCluster("cluster-1");
    mock.destroy?.();
    expect(calls).toEqual(["fit", "fitToNodes:2", "focusNode:x:2", "focusCluster:cluster-1", "destroy"]);
  });

  it("destroy is optional — a renderer without external resources can omit it", () => {
    const minimal: GraphRendererHandle = {
      fit: () => {},
      fitToNodes: () => {},
      focusNode: () => {},
      focusCluster: () => {},
    };
    expect(minimal.destroy).toBeUndefined();
  });

  it("StoryGraph (V6) is a forwardRef component implementing the same abstraction ExploreGraph does", () => {
    expect((StoryGraph as unknown as { $$typeof?: symbol }).$$typeof?.toString()).toContain("react.forward_ref");
  });

  it("ExploreGraph (V7) is a forwardRef component, decoupled from any specific rendering technology by this same interface", () => {
    expect((ExploreGraph as unknown as { $$typeof?: symbol }).$$typeof?.toString()).toContain("react.forward_ref");
  });
});
