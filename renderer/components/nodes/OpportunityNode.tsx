"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "OPPORTUNITY"` nodes. */
export default function OpportunityNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="OPPORTUNITY" />;
}
