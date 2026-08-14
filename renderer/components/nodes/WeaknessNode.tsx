"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "WEAKNESS"` nodes. */
export default function WeaknessNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="WEAKNESS" />;
}
