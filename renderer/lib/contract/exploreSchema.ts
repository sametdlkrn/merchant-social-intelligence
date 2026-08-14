/**
 * Runtime validation for the Explore contract (spec section 3), mirroring
 * `lib/contract/schema.ts`'s pattern exactly but as an independent
 * validator — a STORY contract failing validation must never be
 * misreported through the Explore path or vice versa.
 */
import { z } from "zod";
import { SUPPORTED_EXPLORE_CONTRACT_VERSION } from "./exploreTypes";

const RenderEdgeMetaSchema = z.object({
  importance: z.number(),
  animated: z.boolean(),
  emphasis: z.enum(["high", "normal", "low"]),
});

const ExploreNodeRenderMetaSchema = z.object({
  group: z.enum([
    "STORE",
    "OBSERVATION",
    "EVIDENCE",
    "STRENGTH",
    "WEAKNESS",
    "PATTERN",
    "RISK",
    "OPPORTUNITY",
    "RECOMMENDATION",
    "CONTEXT",
  ]),
  importance: z.number(),
  emphasis: z.enum(["high", "normal", "low"]),
  compact_label: z.string(),
  value_label: z.string().nullable(),
  visual_only: z.boolean().optional(),
});

const ExploreNodeSchema = z.object({
  id: z.string(),
  label: z.string(),
  source: z.string(),
  semantic_type: z.string(),
  confidence: z.number(),
  cluster_id: z.string().nullable(),
  evidence_refs: z.array(z.string()),
  derived: z.boolean(),
  derived_from: z.array(z.string()),
  merchant: z.string().nullable().optional(),
  render: ExploreNodeRenderMetaSchema.nullable(),
  first_seen: z.string().nullable().optional(),
  last_seen: z.string().nullable().optional(),
});

const ExploreEdgeSchema = z.object({
  id: z.string(),
  from: z.string(),
  relation: z.string(),
  to: z.string(),
  confidence: z.number(),
  render: RenderEdgeMetaSchema.nullable(),
  first_seen: z.string().nullable().optional(),
  last_seen: z.string().nullable().optional(),
});

const ExploreClusterSchema = z.object({
  id: z.string(),
  label: z.string(),
  node_ids: z.array(z.string()),
  taxonomy_key: z.string().optional(),
});

const ExploreScopeSchema = z.object({
  type: z.enum(["merchant", "category", "market", "global"]),
  id: z.string(),
  label: z.string(),
});

const ExploreLayoutHintSchema = z.object({
  mode: z.string(),
  density: z.string(),
});

const ExploreStoryRefSchema = z
  .object({
    story_fixture_key: z.string(),
    story_path: z.array(z.string()),
    story_beats_ref: z.string().optional(),
  })
  .nullable()
  .optional();

export const ExploreContractSchema = z.object({
  renderer_contract_version: z.string(),
  view_mode: z.literal("EXPLORE"),
  graph_id: z.string(),
  scope: ExploreScopeSchema,
  nodes: z.array(ExploreNodeSchema),
  edges: z.array(ExploreEdgeSchema),
  clusters: z.array(ExploreClusterSchema),
  metrics: z.record(z.number()).default({}),
  layout_hint: ExploreLayoutHintSchema,
  story_ref: ExploreStoryRefSchema,
});

export type ExploreContractValidationResult =
  | { ok: true; contract: z.infer<typeof ExploreContractSchema> }
  | { ok: false; reason: "SCHEMA_INVALID"; issues: string[] }
  | { ok: false; reason: "UNSUPPORTED_VERSION"; foundVersion: string };

export function validateExploreContract(raw: unknown): ExploreContractValidationResult {
  const parsed = ExploreContractSchema.safeParse(raw);
  if (!parsed.success) {
    return {
      ok: false,
      reason: "SCHEMA_INVALID",
      issues: parsed.error.issues.map((i) => `${i.path.join(".")}: ${i.message}`),
    };
  }
  if (parsed.data.renderer_contract_version !== SUPPORTED_EXPLORE_CONTRACT_VERSION) {
    return { ok: false, reason: "UNSUPPORTED_VERSION", foundVersion: parsed.data.renderer_contract_version };
  }
  return { ok: true, contract: parsed.data };
}
