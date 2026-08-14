/**
 * Renderer abstraction (spec section 6). Nothing outside a concrete
 * renderer implementation (StoryReactFlowRenderer, ExploreReactFlowRenderer,
 * and any future ExploreSigmaRenderer/WebGL renderer) may depend on React
 * Flow directly — callers (toolbars, keyboard shortcuts, search) talk to
 * this interface only, so swapping the Explore rendering technology later
 * never touches the contract/layout/story layers.
 *
 * Implemented via `useImperativeHandle` on the two canvas components
 * (`StoryGraph`, `ExploreGraph`) rather than a class hierarchy — that's
 * the idiomatic React shape for "an object a parent can call imperative
 * methods on", and it satisfies the same decoupling goal.
 */
export interface GraphRendererHandle {
  /** Fit the entire visible graph into the viewport. */
  fit(): void;
  /** Fit only the given node ids into the viewport (e.g. "Fit Story"). */
  fitToNodes(nodeIds: string[]): void;
  /** Center on one node and (for renderers that support it) apply focus dimming. */
  focusNode(nodeId: string, hopDepth?: number): void;
  /** Center on every node belonging to one cluster. */
  focusCluster(clusterId: string): void;
  /** Optional teardown hook for renderers holding external resources (e.g. a WebGL context). */
  destroy?(): void;
}
