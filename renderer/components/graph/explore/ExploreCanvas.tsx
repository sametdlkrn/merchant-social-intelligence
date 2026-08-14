"use client";

import { useMemo } from "react";
import ReactFlow, { Background, BackgroundVariant, MiniMap, type Edge, type Node, ReactFlowProvider } from "reactflow";
import "reactflow/dist/style.css";
import ExploreEvidenceNode from "@/components/nodes/explore/ExploreEvidenceNode";
import ExploreStrengthNode from "@/components/nodes/explore/ExploreStrengthNode";
import ExploreWeaknessNode from "@/components/nodes/explore/ExploreWeaknessNode";
import ExplorePatternNode from "@/components/nodes/explore/ExplorePatternNode";
import ExploreRiskNode from "@/components/nodes/explore/ExploreRiskNode";
import ExploreOpportunityNode from "@/components/nodes/explore/ExploreOpportunityNode";
import ExploreRecommendationNode from "@/components/nodes/explore/ExploreRecommendationNode";
import ExploreContextNode from "@/components/nodes/explore/ExploreContextNode";
import ClusterAggregateNode from "@/components/nodes/explore/ClusterAggregateNode";
import ClusterRegionNode from "@/components/nodes/explore/ClusterRegionNode";
import ExploreEdgeComponent from "@/components/edges/ExploreEdge";
import type { ExploreFlowEdgeData, ExploreFlowNodeData } from "@/lib/adapters/exploreContractToFlow";
import { canvasTokens, semanticGroupTokens } from "@/lib/theme/tokens";

const nodeTypes = {
  exploreEvidence: ExploreEvidenceNode,
  exploreStrength: ExploreStrengthNode,
  exploreWeakness: ExploreWeaknessNode,
  explorePattern: ExplorePatternNode,
  exploreRisk: ExploreRiskNode,
  exploreOpportunity: ExploreOpportunityNode,
  exploreRecommendation: ExploreRecommendationNode,
  exploreContext: ExploreContextNode,
  clusterAggregate: ClusterAggregateNode,
  clusterRegion: ClusterRegionNode,
};

const edgeTypes = { exploreEdge: ExploreEdgeComponent };

export interface ExploreCanvasProps {
  nodes: Node<ExploreFlowNodeData | any>[];
  edges: Edge<ExploreFlowEdgeData>[];
  showMinimap: boolean;
  onNodeClick?: (id: string) => void;
  onNodeHover?: (id: string | null) => void;
  onMoveEnd?: (zoom: number) => void;
  reactFlowRef?: (instance: any) => void;
}

/**
 * React Flow wrapper for Explore mode (spec section 5-6). Kept as its own
 * component — separate from V6's `GraphCanvas` — so STORY's node/edge
 * type registry never has to know about Explore-only types (cluster
 * regions, aggregate nodes), and vice versa.
 */
export function ExploreCanvas({ nodes, edges, showMinimap, onNodeClick, onNodeHover, onMoveEnd, reactFlowRef }: ExploreCanvasProps) {
  const proOptions = useMemo(() => ({ hideAttribution: true }), []);

  return (
    <ReactFlowProvider>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        proOptions={proOptions}
        onInit={reactFlowRef}
        onNodeClick={(_, n) => onNodeClick?.(n.id)}
        onNodeMouseEnter={(_, n) => onNodeHover?.(n.id)}
        onNodeMouseLeave={() => onNodeHover?.(null)}
        onMoveEnd={(_, viewport) => onMoveEnd?.(viewport.zoom)}
        minZoom={0.08}
        maxZoom={2}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        defaultEdgeOptions={{ type: "exploreEdge" }}
        style={{ background: canvasTokens.canvas }}
      >
        <Background variant={BackgroundVariant.Dots} gap={26} size={1} color={canvasTokens.canvasDotted} />
        {showMinimap ? (
          <MiniMap
            pannable
            zoomable
            style={{ background: canvasTokens.surface, border: `1px solid ${canvasTokens.border}` }}
            maskColor="rgba(10,12,16,0.75)"
            nodeColor={(n) => semanticGroupTokens[(n.data as ExploreFlowNodeData)?.node?.render?.group ?? "CONTEXT"]?.accent ?? "#5b6172"}
          />
        ) : null}
      </ReactFlow>
    </ReactFlowProvider>
  );
}
