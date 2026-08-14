"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "OBSERVATION"` nodes. */
export default function InsightNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="OBSERVATION" />;
}
