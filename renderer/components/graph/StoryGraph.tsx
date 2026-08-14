"use client";

import { forwardRef, useImperativeHandle, useMemo, useState } from "react";
import type { ReactFlowInstance } from "reactflow";
import type { RendererContract } from "@/lib/contract/types";
import type { GraphRendererHandle } from "@/lib/renderer/GraphRenderer";
import { rendererContractToFlow } from "@/lib/adapters/rendererContractToFlow";
import { useStoryPlayback } from "@/lib/story/useStoryPlayback";
import { DebugModeContext } from "@/lib/story/debugMode";
import { GraphCanvas } from "./GraphCanvas";
import { GraphControls } from "./GraphControls";
import { GraphLegend } from "./GraphLegend";
import { DebugDrawer } from "./DebugDrawer";
import { NodeDetailPanel } from "./NodeDetailPanel";
import { EmptyGraphState } from "./RendererStates";

export interface StoryGraphProps {
  contract: RendererContract;
  /** Capture-safe UI (spec V7 section 57, shared with Explore): hides
   * controls/legend/debug drawer/selection chrome, keeping only the graph
   * itself. Defaults to false — V6 callers are unaffected. */
  captureMode?: boolean;
}

/**
 * Owns interaction state (playback, hover focus, selection) and merges it
 * onto the adapter's pure `nodes`/`edges` output before handing them to
 * GraphCanvas. The adapter itself stays stateless/pure (spec section 34).
 *
 * Wrapped in `forwardRef`/`useImperativeHandle` (V7 addition, spec section
 * 6) so it implements the same `GraphRendererHandle` abstraction as
 * `ExploreGraph` — this is additive: existing V6 callers that don't pass a
 * ref are completely unaffected.
 */
export const StoryGraph = forwardRef<GraphRendererHandle, StoryGraphProps>(function StoryGraph({ contract, captureMode = false }, ref) {
  const { nodes: baseNodes, edges: baseEdges } = useMemo(() => rendererContractToFlow(contract), [contract]);
  const playback = useStoryPlayback(contract.graph_story.story_beats, contract.graph_story.edges);
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [instance, setInstance] = useState<ReactFlowInstance | null>(null);
  const [debugMode, setDebugMode] = useState(false);

  useImperativeHandle(
    ref,
    () => ({
      fit: () => instance?.fitView({ padding: 0.2, duration: 400 }),
      fitToNodes: (nodeIds: string[]) => instance?.fitView({ nodes: nodeIds.map((id) => ({ id })), padding: 0.35, duration: 400 }),
      focusNode: (nodeId: string) => instance?.fitView({ nodes: [{ id: nodeId }], padding: 0.5, duration: 400 }),
      focusCluster: () => instance?.fitView({ padding: 0.2, duration: 400 }), // STORY mode has no cluster concept — falls back to fit
    }),
    [instance]
  );

  const totalBeats = playback.totalBeats;

  const neighborIds = useMemo(() => {
    if (!hoveredId) return null;
    const ids = new Set<string>([hoveredId]);
    for (const e of baseEdges) {
      if (e.source === hoveredId) ids.add(e.target);
      if (e.target === hoveredId) ids.add(e.source);
    }
    return ids;
  }, [hoveredId, baseEdges]);

  const nodes = useMemo(
    () =>
      baseNodes.map((n) => {
        const revealed = totalBeats === 0 || !n.data.onStoryPath || playback.revealedNodeIds.has(n.id);
        const dimmed = neighborIds ? !neighborIds.has(n.id) : n.data.onStoryPath ? false : contract.view_mode === "STORY";
        return { ...n, data: { ...n.data, __revealed: revealed, __dimmed: dimmed } };
      }),
    [baseNodes, playback.revealedNodeIds, totalBeats, neighborIds, contract.view_mode]
  );

  const edges = useMemo(
    () =>
      baseEdges.map((e) => {
        const revealed = totalBeats === 0 || !e.data!.onStoryPath || playback.revealedEdgeIds.has(e.id);
        const dimmed = neighborIds ? !(neighborIds.has(e.source) && neighborIds.has(e.target)) : false;
        return { ...e, data: { ...e.data!, __revealed: revealed, __dimmed: dimmed } };
      }),
    [baseEdges, playback.revealedEdgeIds, totalBeats, neighborIds]
  );

  const selectedNode = selectedId ? contract.graph_story.nodes.find((n) => n.id === selectedId) ?? null : null;

  if (contract.graph_story.nodes.length === 0) {
    return <EmptyGraphState storyState={contract.story_state} />;
  }

  return (
    <DebugModeContext.Provider value={debugMode}>
      <div className="relative h-full w-full">
        <GraphCanvas
          nodes={nodes}
          edges={edges}
          onNodeClick={(id) => setSelectedId((cur) => (cur === id ? null : id))}
          onNodeHover={setHoveredId}
          onEdgeHover={() => {}}
          reactFlowRef={setInstance}
        />

        {!captureMode ? (
          <div className="pointer-events-none absolute inset-x-3 top-3 flex items-start justify-between gap-2">
            <div className="pointer-events-auto">
              <GraphControls
                instance={instance}
                storyPathNodeIds={contract.graph_story.story_path}
                playback={playback}
                density={contract.graph_story.layout_hint.density}
                debugMode={debugMode}
                onToggleDebugMode={() => setDebugMode((d) => !d)}
              />
            </div>
          </div>
        ) : null}

        {!captureMode ? (
          <div className="pointer-events-none absolute inset-x-3 bottom-3 flex items-end justify-between gap-2">
            <div className="pointer-events-auto">
              <GraphLegend />
            </div>
            <div className="pointer-events-auto">
              <DebugDrawer scores={contract.scores} publishability={contract.publishability} storyFingerprint={contract.story_fingerprint} />
            </div>
          </div>
        ) : null}

        {!captureMode && selectedNode ? (
          <div className="pointer-events-auto">
            <NodeDetailPanel node={selectedNode} onClose={() => setSelectedId(null)} />
          </div>
        ) : null}
      </div>
    </DebugModeContext.Provider>
  );
});
