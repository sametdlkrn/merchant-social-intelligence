/**
 * V8 Motion Contract — a fully separate, additive layer on top of the V5/V7
 * renderer contract (spec section 3). It never replaces or mutates the
 * renderer contract; it only re-expresses an EXISTING story_path/story_beats
 * as a motion composition. If a field isn't already present on the source
 * renderer contract, this layer must not invent it.
 *
 * NO BACKEND STORY -> NO GENERATED SOCIAL STORY (spec section 2): every
 * MotionContract is derived from one specific RendererContract instance and
 * carries that instance's `story_fingerprint`-equivalent via `story_id`.
 */

export const MOTION_CONTRACT_VERSION = "1.0";
export const SOURCE_RENDERER_CONTRACT_VERSION = "1.1";

export type SocialFormat = "9:16" | "4:5" | "1:1" | "16:9";

export type MotionEventType =
  | "SCENE_INTRO"
  | "CAMERA_MOVE"
  | "NODE_REVEAL"
  | "NODE_FOCUS"
  | "EDGE_REVEAL"
  | "EVIDENCE_REVEAL"
  | "PATTERN_FORMATION"
  | "CONTRAST_REVEAL"
  | "INSIGHT_REVEAL"
  | "RECOMMENDATION_REVEAL"
  | "HEADLINE_REVEAL"
  | "FINAL_HOLD"
  | "SCENE_OUTRO";

export type CameraMode = "FIT_NODES" | "FOCUS_NODE" | "FOCUS_CLUSTER" | "PAN_PATH" | "ZOOM_OUT" | "FINAL_OVERVIEW";

export type Easing = "linear" | "easeIn" | "easeOut" | "easeInOut";

export interface CameraKeyframe {
  mode: CameraMode;
  target_node_ids: string[];
  zoom: number;
  x: number;
  y: number;
  start_ms: number;
  duration_ms: number;
  easing: Easing;
}

export interface MotionTimelineEvent {
  start_ms: number;
  end_ms: number;
  type: MotionEventType;
  node_ids: string[];
  edge_ids: string[];
  source_beat_order: number | null; // null for scene-level events (intro/outro/hold) with no backend beat
  intensity: "primary" | "medium" | "subtle";
}

export type BackgroundMode = "STORY_ONLY" | "LOCAL_NEIGHBORHOOD" | "EXPLORE_CONTEXT";

export type MotionPreset = "CALM" | "ANALYTICAL" | "DENSE_INTELLIGENCE" | "DENSE_RESEARCH";

/** Video density presets (V8.5 spec section 8) — a separate knob from
 * MotionPreset: this controls HOW MUCH of the real background network is
 * pulled in, MotionPreset controls camera/edge pacing. */
export type DensityMode = "MINIMAL" | "BALANCED" | "DENSE";

export type BrandingMode = "NONE" | "MINIMAL" | "STANDARD";

export type CaptionPlacement = "TOP" | "BOTTOM" | "OVERLAY_CARD";

export interface SafeZone {
  top: number; // fraction of frame height reserved (0-1)
  bottom: number;
  left: number;
  right: number;
}

export interface MotionBranding {
  mode: BrandingMode;
  logo_slot: boolean;
  watermark: boolean;
  domain_visibility: "SHOW_DOMAIN" | "ANONYMIZE_DOMAIN" | "HIDE_DOMAIN";
}

export interface MotionAudio {
  enabled: boolean;
  track: string | null;
}

export interface MotionCapture {
  /** Export/production frame rate — the ONLY fps a real MP4 is ever
   * encoded at (spec V8.5 section 4/33). */
  fps: number;
  /** Optional lower fps used ONLY for fast dev preview scrubbing; never
   * used for an actual capture/export. */
  preview_fps: number;
  resolution_w: number;
  resolution_h: number;
  capture_mode_v2: boolean;
}

/** Virtual canvas size (spec V8.5 section 25/35) — the logical coordinate
 * space the story + background context are laid out in. The camera plans
 * a WINDOW into this space per keyframe; it is not the same as the output
 * pixel resolution. */
export interface VirtualCanvas {
  width: number;
  height: number;
}

/** Background-context sourcing config (spec V8.5 section 35). */
export interface MotionContext {
  mode: BackgroundMode;
  max_hops: number;
  max_context_nodes: number;
}

export interface MotionContract {
  motion_contract_version: string;
  source_renderer_contract_version: string;
  story_id: string; // = source contract's story_fingerprint
  format: SocialFormat;
  duration_ms: number;
  camera_plan: CameraKeyframe[];
  timeline: MotionTimelineEvent[];
  background_mode: BackgroundMode;
  motion_preset: MotionPreset;
  density_mode: DensityMode;
  virtual_canvas: VirtualCanvas;
  context: MotionContext;
  safe_zone: SafeZone;
  headline_position: CaptionPlacement;
  branding: MotionBranding;
  capture: MotionCapture;
  audio: MotionAudio;
  show_hook: boolean;
}

export const DEFAULT_AUDIO: MotionAudio = { enabled: false, track: null };

export const DEFAULT_MAX_DURATION_MS = 20_000;
