"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "STORE"` nodes. */
export default function StoreNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="STORE" />;
}
