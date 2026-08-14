import type { RendererContract } from "@/lib/contract/types";
import type { DomainVisibilityMode } from "@/lib/explore/domainPrivacy";
import { DEFAULT_DOMAIN_VISIBILITY } from "@/lib/explore/domainPrivacy";
import { computeLayout } from "@/lib/layout";
import type { PositionedNode } from "@/lib/layout";
import { buildMotionTimeline } from "./TimelineBuilder";
import { boundingBox, planCamera } from "./CameraPlanner";
import { durationForBeatCount } from "./duration";
import { safeZoneFor, resolutionFor } from "./formats";
import { DEFAULT_MOTION_PRESET, motionPresetConfig } from "./motionPresets";
import { composeBackground } from "./SceneComposer";
import { layoutContextAroundStory } from "./contextLayout";
import {
  DEFAULT_AUDIO,
  DEFAULT_MAX_DURATION_MS,
  MOTION_CONTRACT_VERSION,
  SOURCE_RENDERER_CONTRACT_VERSION,
  type BackgroundMode,
  type BrandingMode,
  type CaptionPlacement,
  type DensityMode,
  type MotionContract,
  type MotionPreset,
  type SocialFormat,
} from "./MotionContract";

export interface MotionEngineOptions {
  format: SocialFormat;
  motionPreset?: MotionPreset;
  backgroundMode?: BackgroundMode; // defaults to the preset's own background mode
  densityMode?: DensityMode; // defaults to the preset's own density mode
  brandingMode?: BrandingMode;
  headlinePosition?: CaptionPlacement;
  showHeadline?: boolean;
  showHook?: boolean;
  includeOutro?: boolean;
  maxDurationMs?: number;
  domainVisibility?: DomainVisibilityMode;
  fps?: number;
  previewFps?: number;
  shortPreview?: boolean; // spec V8.5 section 3 — explicit opt-in only, never a default
  maxContextNodes?: number;
}

/** Everything MotionEngine additionally computed that isn't part of the
 * wire contract but downstream renderers/tests need (story/context layout
 * positions in the shared coordinate space). */
export interface MotionBuildResult {
  motion: MotionContract;
  storyPositions: PositionedNode[];
  contextPositions: PositionedNode[];
  contextFellBack: boolean;
  contextFallbackReason: string | null;
}

/**
 * The single entry point that turns an EXISTING renderer contract's story
 * into a MotionContract (spec sections 3, 9-16; V8.5 sections 6, 10-11,
 * 25-26). Every downstream field is derived from `contract.graph_story`
 * plus the SAME store's real Explore-fixture background (never
 * fabricated) — no claim, pattern, relationship, or recommendation is
 * invented here. Pure/deterministic: same contract + same options ->
 * byte-identical MotionContract, always (spec section 47).
 */
export function buildMotionContractFull(contract: RendererContract, options: MotionEngineOptions): MotionBuildResult {
  const preset = options.motionPreset ?? DEFAULT_MOTION_PRESET;
  const presetConfig = motionPresetConfig(preset);
  const backgroundMode = options.backgroundMode ?? presetConfig.backgroundMode;
  const densityMode = options.densityMode ?? presetConfig.densityMode;
  const brandingMode = options.brandingMode ?? "MINIMAL";
  const showHeadline = options.showHeadline ?? true;
  const showHook = options.showHook ?? true;
  const includeOutro = options.includeOutro ?? true;
  const maxDurationMs = options.maxDurationMs ?? DEFAULT_MAX_DURATION_MS;
  const domainVisibility = options.domainVisibility ?? DEFAULT_DOMAIN_VISIBILITY;
  const fps = options.fps ?? 30;
  const previewFps = options.previewFps ?? 24;
  const maxContextNodes = options.maxContextNodes;

  const story = contract.graph_story;
  const beats = story.story_beats;
  const durationMs = durationForBeatCount(beats.length, maxDurationMs, { shortPreview: options.shortPreview });

  const timeline = buildMotionTimeline(beats, story.edges, story.nodes, durationMs, {
    showHeadline,
    includeOutro,
    headlinePresent: !!contract.headline,
  });

  const storyPositions = computeLayout(story.nodes, story.clusters, story.layout_hint);
  const safeZone = safeZoneFor(options.format);
  const storyPathIds = story.story_path.length > 0 ? story.story_path : story.nodes.map((n) => n.id);

  const resolution = resolutionFor(options.format);
  const aspect = resolution.w / resolution.h;

  const background = composeBackground(backgroundMode, densityMode, contract.store, maxContextNodes);
  const contextPositions = background.context ? layoutContextAroundStory(background.context, storyPositions, aspect) : [];

  const cameraPlan = planCamera(timeline, storyPositions, contextPositions, story.edges, story.clusters, storyPathIds, safeZone, aspect);

  const allPositions = [...storyPositions, ...contextPositions];
  const canvasBox = allPositions.length > 0 ? boundingBox(allPositions) : { minX: 0, maxX: 400, minY: 0, maxY: 400 };
  const virtualCanvas = {
    width: Math.max(canvasBox.maxX - canvasBox.minX, 400) + 400,
    height: Math.max(canvasBox.maxY - canvasBox.minY, 400) + 400,
  };

  const motion: MotionContract = {
    motion_contract_version: MOTION_CONTRACT_VERSION,
    source_renderer_contract_version: contract.renderer_contract_version || SOURCE_RENDERER_CONTRACT_VERSION,
    story_id: contract.story_fingerprint || contract.store,
    format: options.format,
    duration_ms: durationMs,
    camera_plan: cameraPlan,
    timeline,
    background_mode: background.modeUsed,
    motion_preset: preset,
    density_mode: densityMode,
    virtual_canvas: virtualCanvas,
    context: {
      mode: backgroundMode,
      max_hops: presetConfig.neighborhoodHops,
      max_context_nodes: maxContextNodes ?? 64,
    },
    safe_zone: safeZone,
    headline_position: options.headlinePosition ?? "TOP",
    branding: {
      mode: brandingMode,
      logo_slot: brandingMode === "STANDARD",
      watermark: brandingMode !== "NONE",
      domain_visibility: domainVisibility,
    },
    capture: {
      fps,
      preview_fps: Math.min(previewFps, fps),
      resolution_w: resolution.w,
      resolution_h: resolution.h,
      capture_mode_v2: true,
    },
    audio: DEFAULT_AUDIO,
    show_hook: showHook,
  };

  return {
    motion,
    storyPositions,
    contextPositions,
    contextFellBack: background.fellBack,
    contextFallbackReason: background.fallbackReason,
  };
}

/** Convenience wrapper for callers that only need the contract itself
 * (most tests, capture script). */
export function buildMotionContract(contract: RendererContract, options: MotionEngineOptions): MotionContract {
  return buildMotionContractFull(contract, options).motion;
}
