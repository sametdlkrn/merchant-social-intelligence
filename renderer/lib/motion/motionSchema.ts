import { z } from "zod";
import { MOTION_CONTRACT_VERSION } from "./MotionContract";
import type { MotionContract } from "./MotionContract";

const CameraKeyframeSchema = z.object({
  mode: z.enum(["FIT_NODES", "FOCUS_NODE", "FOCUS_CLUSTER", "PAN_PATH", "ZOOM_OUT", "FINAL_OVERVIEW"]),
  target_node_ids: z.array(z.string()),
  zoom: z.number(),
  x: z.number(),
  y: z.number(),
  start_ms: z.number().nonnegative(),
  duration_ms: z.number().nonnegative(),
  easing: z.enum(["linear", "easeIn", "easeOut", "easeInOut"]),
});

const TimelineEventSchema = z.object({
  start_ms: z.number().nonnegative(),
  end_ms: z.number().nonnegative(),
  type: z.enum([
    "SCENE_INTRO",
    "CAMERA_MOVE",
    "NODE_REVEAL",
    "NODE_FOCUS",
    "EDGE_REVEAL",
    "EVIDENCE_REVEAL",
    "PATTERN_FORMATION",
    "CONTRAST_REVEAL",
    "INSIGHT_REVEAL",
    "RECOMMENDATION_REVEAL",
    "HEADLINE_REVEAL",
    "FINAL_HOLD",
    "SCENE_OUTRO",
  ]),
  node_ids: z.array(z.string()),
  edge_ids: z.array(z.string()),
  source_beat_order: z.number().nullable(),
  intensity: z.enum(["primary", "medium", "subtle"]),
});

export const MotionContractSchema = z.object({
  motion_contract_version: z.string(),
  source_renderer_contract_version: z.string(),
  story_id: z.string(),
  format: z.enum(["9:16", "4:5", "1:1", "16:9"]),
  duration_ms: z.number().positive(),
  camera_plan: z.array(CameraKeyframeSchema),
  timeline: z.array(TimelineEventSchema),
  background_mode: z.enum(["STORY_ONLY", "LOCAL_NEIGHBORHOOD", "EXPLORE_CONTEXT"]),
  motion_preset: z.enum(["CALM", "ANALYTICAL", "DENSE_INTELLIGENCE", "DENSE_RESEARCH"]),
  density_mode: z.enum(["MINIMAL", "BALANCED", "DENSE"]),
  virtual_canvas: z.object({
    width: z.number().positive(),
    height: z.number().positive(),
  }),
  context: z.object({
    mode: z.enum(["STORY_ONLY", "LOCAL_NEIGHBORHOOD", "EXPLORE_CONTEXT"]),
    max_hops: z.number().nonnegative(),
    max_context_nodes: z.number().nonnegative(),
  }),
  safe_zone: z.object({
    top: z.number().min(0).max(1),
    bottom: z.number().min(0).max(1),
    left: z.number().min(0).max(1),
    right: z.number().min(0).max(1),
  }),
  headline_position: z.enum(["TOP", "BOTTOM", "OVERLAY_CARD"]),
  branding: z.object({
    mode: z.enum(["NONE", "MINIMAL", "STANDARD"]),
    logo_slot: z.boolean(),
    watermark: z.boolean(),
    domain_visibility: z.enum(["SHOW_DOMAIN", "ANONYMIZE_DOMAIN", "HIDE_DOMAIN"]),
  }),
  capture: z.object({
    fps: z.number().positive(),
    preview_fps: z.number().positive(),
    resolution_w: z.number().positive(),
    resolution_h: z.number().positive(),
    capture_mode_v2: z.boolean(),
  }),
  audio: z.object({
    enabled: z.boolean(),
    track: z.string().nullable(),
  }),
  show_hook: z.boolean(),
});

export type MotionContractValidationResult =
  | { ok: true; contract: MotionContract }
  | { ok: false; reason: "SCHEMA_INVALID"; details: string }
  | { ok: false; reason: "UNSUPPORTED_VERSION"; details: string };

/**
 * Mirrors the renderer contract's own validator (`validateExploreContract`,
 * `validateRendererContract`) — a distinct SCHEMA_INVALID vs
 * UNSUPPORTED_VERSION result, kept independent so a motion-layer failure
 * can never be misreported through the STORY/EXPLORE validators or vice
 * versa.
 */
export function validateMotionContract(raw: unknown): MotionContractValidationResult {
  const parsed = MotionContractSchema.safeParse(raw);
  if (!parsed.success) {
    return { ok: false, reason: "SCHEMA_INVALID", details: parsed.error.message };
  }
  if (parsed.data.motion_contract_version !== MOTION_CONTRACT_VERSION) {
    return {
      ok: false,
      reason: "UNSUPPORTED_VERSION",
      details: `Expected ${MOTION_CONTRACT_VERSION}, got ${parsed.data.motion_contract_version}`,
    };
  }
  return { ok: true, contract: parsed.data as MotionContract };
}
