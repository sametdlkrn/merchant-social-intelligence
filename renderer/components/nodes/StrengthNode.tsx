"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "STRENGTH"` nodes. */
export default function StrengthNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="STRENGTH" />;
}
