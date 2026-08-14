"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "CONTEXT"` nodes. */
export default function ContextNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="CONTEXT" />;
}
