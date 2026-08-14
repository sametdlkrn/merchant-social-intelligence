"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "RISK"` nodes. */
export default function RiskNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="RISK" />;
}
