"use client";

import type { NodeProps } from "reactflow";
import { BaseNode } from "./BaseNode";
import type { FlowNodeData } from "@/lib/adapters/rendererContractToFlow";

/** Renders backend `render.group === "EVIDENCE"` nodes. */
export default function EvidenceNode(props: NodeProps<FlowNodeData>) {
  return <BaseNode {...props} group="EVIDENCE" />;
}
