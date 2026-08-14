"use client";

import { forwardRef, useEffect, useImperativeHandle, useMemo, useState } from "react";
import type { ReactFlowInstance } from "reactflow";
import type { ExploreContract } from "@/lib/contract/exploreTypes";
import type { GraphRendererHandle } from "@/lib/renderer/GraphRenderer";
import { exploreContractToFlow } from "@/lib/adapters/exploreContractToFlow";
import { applyClusterCollapse } from "@/lib/explore/clusterCollapse";
import {
  edgesPassingDensityFilter,
  nodesPassingImportanceFilter,
  nodesPassingSemanticFilter,
  nodesPassingSourceFilter,
  type EdgeDensityFilter,
  type ImportanceFilter,
} from "@/lib/explore/filters";
import { searchNodes } from "@/lib/explore/search";
import { hopNeighborhood } from "@/lib/explore/neighborhood";
import { findShortestPath, type PathResult } from "@/lib/explore/pathfinder";
import { resolveStoryOverlay, beatsForStoryPath, storyFixtureKeyForNode } from "@/lib/explore/storyOverlay";
import { zoomLevelFor } from "@/lib/explore/semanticZoom";
import { ZoomLevelContext } from "@/lib/explore/zoomLevelContext";
import { DebugModeContext, useDebugMode } from "@/lib/story/debugMode";
import { useStoryPlayback } from "@/lib/story/useStoryPlayback";
import { computeVisualDegrees } from "@/lib/explore/metrics";
import { ExploreCanvas } from "./ExploreCanvas";
import { ExploreToolbar } from "./ExploreToolbar";
import { ExploreDetailDrawer } from "./ExploreDetailDrawer";
import { PerformancePanel } from "./PerformancePanel";
import type { SemanticGroup } from "@/lib/contract/types";
import { EmptyExploreState, TooLargeGraphWarning } from "./ExploreStates";

export interface ExploreGraphProps {
  contract: ExploreContract;
  captureMode: boolean;
  onViewAsStory?: (fixtureKey: string) => void;
  /** Opens with "Show Story Path" already on — used by the
   * `/explore/story-overlay` regression route so the overlay is visible
   * without requiring a click. */
  initialShowStoryOverlay?: boolean;
}

const LARGE_GRAPH_NODE_THRESHOLD = 1000;

export const ExploreGraph = forwardRef<GraphRendererHandle, ExploreGraphProps>(function ExploreGraph(
  { contract, captureMode, onViewAsStory, initialShowStoryOverlay = false },
  ref
) {
  const [instance, setInstance] = useState<ReactFlowInstance | null>(null);
  const [collapsedClusters, setCollapsedClusters] = useState<Set<string>>(new Set());
  const [edgeDensity, setEdgeDensity] = useState<EdgeDensityFilter>("IMPORTANT");
  const [importanceFilter, setImportanceFilter] = useState<ImportanceFilter>("all");
  const [activeGroups, setActiveGroups] = useState<Set<SemanticGroup>>(new Set());
  const [activeSources, setActiveSources] = useState<Set<string>>(new Set());
  const [searchQuery, setSearchQuery] = useState("");
  const [focusedNodeId, setFocusedNodeId] = useState<string | null>(null);
  const [focusHops, setFocusHops] = useState<1 | 2 | 3>(1);
  const [pathFrom, setPathFrom] = useState<string | null>(null);
  const [pathTo, setPathTo] = useState<string | null>(null);
  const [pathResult, setPathResult] = useState<PathResult | null>(null);
  const [showStoryOverlay, setShowStoryOverlay] = useState(initialShowStoryOverlay);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [zoomLevel, setZoomLevel] = useState(zoomLevelFor(0.5));
  const [showMinimap, setShowMinimap] = useState(false);
  const [debugMode, setDebugMode] = useState(false);
  const [perf, setPerf] = useState({ layoutMs: 0, adaptMs: 0 });
  const debugFromParent = useDebugMode();

  useImperativeHandle(
    ref,
    () => ({
      fit: () => instance?.fitView({ padding: 0.2, duration: 400 }),
      fitToNodes: (nodeIds: string[]) => instance?.fitView({ nodes: nodeIds.map((id) => ({ id })), padding: 0.3, duration: 400 }),
      focusNode: (nodeId: string, hopDepth = 1) => {
        setFocusedNodeId(nodeId);
        setFocusHops((hopDepth as 1 | 2 | 3) ?? 1);
        instance?.fitView({ nodes: [{ id: nodeId }], padding: 0.6, duration: 400 });
      },
      focusCluster: (clusterId: string) => {
        const cluster = contract.clusters.find((c) => c.id === clusterId);
        if (cluster) instance?.fitView({ nodes: cluster.node_ids.map((id) => ({ id })), padding: 0.3, duration: 400 });
      },
    }),
    [instance, contract.clusters]
  );

  // --- Cluster collapse -> filters -> adapter pipeline -------------------
  const collapsed = useMemo(() => {
    const t0 = typeof performance !== "undefined" ? performance.now() : 0;
    const result = applyClusterCollapse(contract.nodes, contract.edges, contract.clusters, collapsedClusters);
    const t1 = typeof performance !== "undefined" ? performance.now() : 0;
    return { ...result, ms: t1 - t0 };
  }, [contract.nodes, contract.edges, contract.clusters, collapsedClusters]);

  const storyOverlay = useMemo(() => resolveStoryOverlay(contract.story_ref, contract.edges), [contract.story_ref, contract.edges]);
  const storyBeats = useMemo(() => beatsForStoryPath(contract.story_ref?.story_path ?? []), [contract.story_ref]);
  const playback = useStoryPlayback(showStoryOverlay ? storyBeats : [], contract.edges);

  const visibleNodeIds = useMemo(() => {
    const importanceOk = nodesPassingImportanceFilter(collapsed.nodes, importanceFilter);
    const semanticOk = nodesPassingSemanticFilter(collapsed.nodes, activeGroups);
    const sourceOk = nodesPassingSourceFilter(collapsed.nodes, activeSources);
    const ids = new Set<string>();
    for (const n of collapsed.nodes) {
      // Aggregate nodes always pass filters — collapsing a cluster
      // shouldn't require re-configuring filters to keep seeing it.
      if (n.render?.visual_only || (importanceOk.has(n.id) && semanticOk.has(n.id) && sourceOk.has(n.id))) {
        ids.add(n.id);
      }
    }
    return ids;
  }, [collapsed.nodes, importanceFilter, activeGroups, activeSources]);

  const visibleEdges = useMemo(
    () => edgesPassingDensityFilter(collapsed.edges, edgeDensity, storyOverlay.edgeIds),
    [collapsed.edges, edgeDensity, storyOverlay.edgeIds]
  );

  const searchMatchIds = useMemo(() => new Set(searchNodes(collapsed.nodes, contract.clusters, searchQuery)), [collapsed.nodes, contract.clusters, searchQuery]);

  const focusNeighborhood = useMemo(
    () => (focusedNodeId ? hopNeighborhood(focusedNodeId, collapsed.edges, focusHops) : null),
    [focusedNodeId, collapsed.edges, focusHops]
  );

  const degrees = useMemo(() => computeVisualDegrees(collapsed.nodes, collapsed.edges), [collapsed.nodes, collapsed.edges]);

  const { nodes: baseFlowNodes, edges: baseFlowEdges, regions } = useMemo(() => {
    const t0 = typeof performance !== "undefined" ? performance.now() : 0;
    const result = exploreContractToFlow(collapsed.nodes, visibleEdges, contract.clusters);
    const t1 = typeof performance !== "undefined" ? performance.now() : 0;
    setPerf((p) => ({ ...p, adaptMs: Math.round((t1 - t0) * 100) / 100 }));
    return result;
  }, [collapsed.nodes, visibleEdges, contract.clusters]);

  useEffect(() => {
    setPerf((p) => ({ ...p, layoutMs: Math.round(collapsed.ms * 100) / 100 }));
  }, [collapsed.ms]);

  const showStoryPathHighlight = showStoryOverlay;
  const revealedByPlayback = playback.totalBeats > 0 ? playback.revealedNodeIds : null;

  const regionNodes = useMemo(() => {
    const clusterById = new Map(contract.clusters.map((c) => [c.id, c]));
    return regions.map((r) => {
      const cluster = clusterById.get(r.clusterId);
      const isCollapsed = collapsedClusters.has(r.clusterId);
      return {
        id: `region:${r.clusterId}`,
        type: "clusterRegion",
        position: { x: r.x, y: r.y },
        data: {
          label: cluster?.label ?? r.clusterId,
          count: cluster?.node_ids.length ?? 0,
          width: r.width,
          height: r.height,
          collapsed: isCollapsed,
          visible: zoomLevel <= 1 && !isCollapsed,
        },
        draggable: false,
        selectable: false,
        zIndex: -10,
      };
    });
  }, [regions, contract.clusters, collapsedClusters, zoomLevel]);

  const flowNodes = useMemo(() => {
    const decorated = baseFlowNodes.map((n) => {
      const hidden = !visibleNodeIds.has(n.id);
      const inFocus = focusNeighborhood ? focusNeighborhood.has(n.id) : true;
      const onStoryPath = storyOverlay.nodeIds.has(n.id);
      const dimmed = focusNeighborhood
        ? !inFocus
        : showStoryPathHighlight
          ? !onStoryPath
          : false;
      const revealed = !revealedByPlayback || !onStoryPath || revealedByPlayback.has(n.id);
      const highlighted = searchMatchIds.has(n.id) || (pathResult?.nodeIds.includes(n.id) ?? false) || (showStoryPathHighlight && onStoryPath);
      return { ...n, data: { ...n.data, __hidden: hidden || !revealed, __dimmed: dimmed, __highlighted: highlighted } };
    });
    return [...regionNodes, ...decorated];
  }, [baseFlowNodes, visibleNodeIds, focusNeighborhood, storyOverlay.nodeIds, showStoryPathHighlight, revealedByPlayback, searchMatchIds, pathResult, regionNodes]);

  const flowEdges = useMemo(() => {
    return baseFlowEdges.map((e) => {
      const hidden = !visibleNodeIds.has(e.source) || !visibleNodeIds.has(e.target);
      const inFocus = focusNeighborhood ? focusNeighborhood.has(e.source) && focusNeighborhood.has(e.target) : true;
      const onStoryPath = storyOverlay.edgeIds.has(e.id);
      const onFoundPath = pathResult?.edgeIds.includes(e.id) ?? false;
      const dimmed = focusNeighborhood ? !inFocus : showStoryPathHighlight ? !onStoryPath : false;
      const revealed = !revealedByPlayback || !onStoryPath || (playback.revealedEdgeIds.has(e.id));
      const highlighted = onFoundPath || (showStoryPathHighlight && onStoryPath);
      return { ...e, data: { ...e.data!, __hidden: hidden || (showStoryPathHighlight && revealedByPlayback ? !revealed : false), __dimmed: dimmed, __highlighted: highlighted } };
    });
  }, [baseFlowEdges, visibleNodeIds, focusNeighborhood, storyOverlay.edgeIds, showStoryPathHighlight, revealedByPlayback, playback.revealedEdgeIds, pathResult]);

  const selectedNode = selectedNodeId ? collapsed.nodes.find((n) => n.id === selectedNodeId) ?? null : null;
  const selectedIncoming = selectedNodeId ? collapsed.edges.filter((e) => e.to === selectedNodeId) : [];
  const selectedOutgoing = selectedNodeId ? collapsed.edges.filter((e) => e.from === selectedNodeId) : [];

  const handleNodeClick = (id: string) => {
    if (id.startsWith("region:")) return;
    setSelectedNodeId((cur) => (cur === id ? null : id));
  };

  const handlePickForPath = (role: "from" | "to") => {
    if (!selectedNodeId) return;
    if (role === "from") setPathFrom(selectedNodeId);
    else setPathTo(selectedNodeId);
  };

  const runFindConnection = () => {
    if (!pathFrom || !pathTo) return;
    setPathResult(findShortestPath(pathFrom, pathTo, collapsed.edges));
  };

  const viewAsStoryKey = selectedNodeId ? storyFixtureKeyForNode(contract.story_ref, selectedNodeId) : null;

  if (contract.nodes.length === 0) return <EmptyExploreState scope={contract.scope} />;

  return (
    <DebugModeContext.Provider value={debugMode || debugFromParent}>
      <ZoomLevelContext.Provider value={zoomLevel}>
        <div className="relative h-full w-full">
          {contract.nodes.length > LARGE_GRAPH_NODE_THRESHOLD && !captureMode ? <TooLargeGraphWarning count={contract.nodes.length} /> : null}

          <ExploreCanvas
            nodes={flowNodes}
            edges={flowEdges}
            showMinimap={showMinimap}
            onNodeClick={handleNodeClick}
            onMoveEnd={(zoom) => setZoomLevel(zoomLevelFor(zoom))}
            reactFlowRef={setInstance}
          />

          {!captureMode ? (
            <ExploreToolbar
              clusters={contract.clusters}
              collapsedClusters={collapsedClusters}
              onToggleCluster={(id) =>
                setCollapsedClusters((prev) => {
                  const next = new Set(prev);
                  next.has(id) ? next.delete(id) : next.add(id);
                  return next;
                })
              }
              edgeDensity={edgeDensity}
              onEdgeDensityChange={setEdgeDensity}
              importanceFilter={importanceFilter}
              onImportanceFilterChange={setImportanceFilter}
              activeGroups={activeGroups}
              onToggleGroup={(g) =>
                setActiveGroups((prev) => {
                  const next = new Set(prev);
                  next.has(g) ? next.delete(g) : next.add(g);
                  return next;
                })
              }
              sources={Array.from(new Set(contract.nodes.map((n) => n.source)))}
              activeSources={activeSources}
              onToggleSource={(s) =>
                setActiveSources((prev) => {
                  const next = new Set(prev);
                  next.has(s) ? next.delete(s) : next.add(s);
                  return next;
                })
              }
              searchQuery={searchQuery}
              onSearchChange={setSearchQuery}
              searchMatchCount={searchMatchIds.size}
              onFocusFirstMatch={() => {
                const first = Array.from(searchMatchIds)[0];
                if (first) {
                  setFocusedNodeId(first);
                  instance?.fitView({ nodes: [{ id: first }], padding: 0.6, duration: 400 });
                }
              }}
              focusedNodeId={focusedNodeId}
              focusHops={focusHops}
              onFocusHopsChange={setFocusHops}
              onClearFocus={() => setFocusedNodeId(null)}
              pathFrom={pathFrom}
              pathTo={pathTo}
              pathResult={pathResult}
              onPickPathFrom={() => handlePickForPath("from")}
              onPickPathTo={() => handlePickForPath("to")}
              onFindConnection={runFindConnection}
              onClearPath={() => {
                setPathFrom(null);
                setPathTo(null);
                setPathResult(null);
              }}
              hasStoryRef={Boolean(contract.story_ref)}
              showStoryOverlay={showStoryOverlay}
              onToggleStoryOverlay={() => setShowStoryOverlay((v) => !v)}
              playback={playback}
              showMinimap={showMinimap}
              onToggleMinimap={() => setShowMinimap((v) => !v)}
              debugMode={debugMode}
              onToggleDebugMode={() => setDebugMode((v) => !v)}
              onFit={() => instance?.fitView({ padding: 0.2, duration: 400 })}
            />
          ) : null}

          {!captureMode && debugMode ? (
            <PerformancePanel
              nodeCount={contract.nodes.length}
              edgeCount={contract.edges.length}
              clusterCount={contract.clusters.length}
              visibleNodeCount={visibleNodeIds.size}
              visibleEdgeCount={flowEdges.filter((e) => !e.data?.__hidden).length}
              layoutMs={perf.layoutMs}
              adaptMs={perf.adaptMs}
            />
          ) : null}

          {!captureMode && selectedNode ? (
            <ExploreDetailDrawer
              node={selectedNode}
              cluster={contract.clusters.find((c) => c.id === selectedNode.cluster_id) ?? null}
              degree={degrees.get(selectedNode.id) ?? { degree: 0, inDegree: 0, outDegree: 0 }}
              incoming={selectedIncoming}
              outgoing={selectedOutgoing}
              onClose={() => setSelectedNodeId(null)}
              onPickPathFrom={() => handlePickForPath("from")}
              onPickPathTo={() => handlePickForPath("to")}
              viewAsStoryKey={viewAsStoryKey}
              onViewAsStory={onViewAsStory}
            />
          ) : null}
        </div>
      </ZoomLevelContext.Provider>
    </DebugModeContext.Provider>
  );
});
