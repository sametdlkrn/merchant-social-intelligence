/**
 * Runtime validation for the backend renderer contract, using Zod.
 *
 * The frontend must never silently accept a malformed or version-mismatched
 * payload — validation happens once, at the boundary, before anything else
 * (adapter, layout, components) touches the data.
 */
import { z } from "zod";
import { SUPPORTED_RENDERER_CONTRACT_VERSION } from "./types";

const RenderNodeMetaSchema = z.object({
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
  depth: z.number(),
  compact_label: z.string(),
  value_label: z.string().nullable(),
  emphasis: z.enum(["high", "normal", "low"]),
});

const RenderEdgeMetaSchema = z.object({
  importance: z.number(),
  animated: z.boolean(),
  emphasis: z.enum(["high", "normal", "low"]),
});

const GraphNodeSchema = z.object({
  id: z.string(),
  label: z.string(),
  source: z.string(),
  semantic_type: z.string(),
  confidence: z.number(),
  evidence_refs: z.array(z.string()),
  derived: z.boolean(),
  derived_from: z.array(z.string()),
  render: RenderNodeMetaSchema.nullable(),
});

const GraphEdgeSchema = z.object({
  id: z.string(),
  from: z.string(),
  relation: z.string(),
  to: z.string(),
  confidence: z.number(),
  render: RenderEdgeMetaSchema.nullable(),
});

const StoryBeatSchema = z.object({
  order: z.number(),
  type: z.string(),
  node_ids: z.array(z.string()),
});

const GraphClusterSchema = z.object({
  id: z.string(),
  label: z.string(),
  node_ids: z.array(z.string()),
});

const LayoutHintSchema = z.object({
  mode: z.string(),
  direction: z.string(),
  density: z.string(),
});

const GraphStorySchema = z.object({
  nodes: z.array(GraphNodeSchema),
  edges: z.array(GraphEdgeSchema),
  story_path: z.array(z.string()),
  story_beats: z.array(StoryBeatSchema),
  clusters: z.array(GraphClusterSchema),
  layout_hint: LayoutHintSchema,
});

const PrimaryPatternRefSchema = z
  .object({
    pattern_id: z.string(),
    confidence: z.number(),
    alignment_score: z.number(),
  })
  .nullable();

const SecondaryPatternSchema = z.object({
  pattern_id: z.string(),
  confidence: z.number(),
});

const ContractScoresSchema = z.object({
  social: z.number(),
  graph_quality: z.number(),
  story_candidate: z.number(),
  novelty: z.number(),
  story_pattern_alignment: z.number(),
});

const PublishabilityInfoSchema = z.object({
  label: z.string(),
  code: z.string().optional(),
  summary: z.string().optional(),
});

export const RendererContractSchema = z.object({
  renderer_contract_version: z.string(),
  store: z.string(),
  view_mode: z.string(),
  story_state: z.string(),
  story_archetype: z.string().nullable(),
  headline: z.string().nullable(),
  hook: z.string().nullable(),
  graph_story: GraphStorySchema,
  key_insight: z.string().nullable(),
  primary_pattern: PrimaryPatternRefSchema,
  secondary_patterns: z.array(SecondaryPatternSchema),
  scores: ContractScoresSchema,
  publishability: PublishabilityInfoSchema,
  story_fingerprint: z.string(),
});

export type ContractValidationResult =
  | { ok: true; contract: z.infer<typeof RendererContractSchema> }
  | { ok: false; reason: "SCHEMA_INVALID"; issues: string[] }
  | { ok: false; reason: "UNSUPPORTED_VERSION"; foundVersion: string };

/**
 * Validates raw JSON against the contract shape, THEN checks the version.
 * Shape errors are reported before version errors so a malformed payload
 * on the current version doesn't get misreported as a version problem.
 */
export function validateRendererContract(raw: unknown): ContractValidationResult {
  const parsed = RendererContractSchema.safeParse(raw);
  if (!parsed.success) {
    return {
      ok: false,
      reason: "SCHEMA_INVALID",
      issues: parsed.error.issues.map((i) => `${i.path.join(".")}: ${i.message}`),
    };
  }
  if (parsed.data.renderer_contract_version !== SUPPORTED_RENDERER_CONTRACT_VERSION) {
    return { ok: false, reason: "UNSUPPORTED_VERSION", foundVersion: parsed.data.renderer_contract_version };
  }
  return { ok: true, contract: parsed.data };
}
