"use client";

import type { NodeProps } from "reactflow";
import { BaseExploreNode } from "./BaseExploreNode";
import type { ExploreFlowNodeData } from "@/lib/adapters/exploreContractToFlow";

export default function ExploreRecommendationNode(props: NodeProps<ExploreFlowNodeData>) {
  return <BaseExploreNode {...props} group="RECOMMENDATION" />;
}
