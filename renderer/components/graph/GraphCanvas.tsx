"use client";

import { useMemo } from "react";
import ReactFlow, { Background, BackgroundVariant, type Edge, type Node, ReactFlowProvider } from "reactflow";
import "reactflow/dist/style.css";
import EvidenceNode from "@/components/nodes/EvidenceNode";
import StrengthNode from "@/components/nodes/StrengthNode";
import WeaknessNode from "@/components/nodes/WeaknessNode";
import PatternNode from "@/components/nodes/PatternNode";
import RiskNode from "@/components/nodes/RiskNode";
import OpportunityNode from "@/components/nodes/OpportunityNode";
import RecommendationNode from "@/components/nodes/RecommendationNode";
import ContextNode from "@/components/nodes/ContextNode";
import InsightNode from "@/components/nodes/InsightNode";
import StoreNode from "@/components/nodes/StoreNode";
import IntelligenceEdge from "@/components/edges/IntelligenceEdge";
import StoryPathEdge from "@/components/edges/StoryPathEdge";
import type { FlowEdgeData, FlowNodeData } from "@/lib/adapters/rendererContractToFlow";
import { canvasTokens } from "@/lib/theme/tokens";

const nodeTypes = {
  evidence: EvidenceNode,
  strength: StrengthNode,
  weakness: WeaknessNode,
  pattern: PatternNode,
  risk: RiskNode,
  opportunity: OpportunityNode,
  recommendation: RecommendationNode,
  context: ContextNode,
  observation: InsightNode,
  store: StoreNode,
};

const edgeTypes = {
  intelligence: IntelligenceEdge,
  storyPath: StoryPathEdge,
};

export interface GraphCanvasProps {
  nodes: Node<FlowNodeData>[];
  edges: Edge<FlowEdgeData>[];
  onNodeClick?: (id: string) => void;
  onNodeHover?: (id: string | null) => void;
  onEdgeHover?: (id: string | null) => void;
  reactFlowRef?: (instance: any) => void;
}

/**
 * Thin React Flow wrapper (spec section 34: adapter output goes straight
 * in here, no re-shaping). Dark dotted canvas, built-in zoom/pan/fitView,
 * no MiniMap by default (spec section 30 — keep control clutter down).
 */
export function GraphCanvas({ nodes, edges, onNodeClick, onNodeHover, onEdgeHover, reactFlowRef }: GraphCanvasProps) {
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
        onEdgeMouseEnter={(_, e) => onEdgeHover?.(e.id)}
        onEdgeMouseLeave={() => onEdgeHover?.(null)}
        minZoom={0.2}
        maxZoom={2}
        fitView
        fitViewOptions={{ padding: 0.25 }}
        defaultEdgeOptions={{ type: "intelligence" }}
        style={{ background: canvasTokens.canvas }}
      >
        <Background variant={BackgroundVariant.Dots} gap={22} size={1} color={canvasTokens.canvasDotted} />
      </ReactFlow>
    </ReactFlowProvider>
  );
}
