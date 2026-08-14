"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "PATTERN"` nodes. */
export default function PatternNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="PATTERN" />;
}
