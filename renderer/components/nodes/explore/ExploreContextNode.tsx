"use client";

import type { NodeProps } from "reactflow";
import { BaseExploreNode } from "./BaseExploreNode";
import type { ExploreFlowNodeData } from "@/lib/adapters/exploreContractToFlow";

export default function ExploreContextNode(props: NodeProps<ExploreFlowNodeData>) {
  return <BaseExploreNode {...props} group="CONTEXT" />;
}
