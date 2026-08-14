"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "RECOMMENDATION"` nodes. */
export default function RecommendationNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="RECOMMENDATION" />;
}
