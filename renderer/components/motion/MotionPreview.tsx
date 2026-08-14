"use client";

import { forwardRef, useEffect, useImperativeHandle, useMemo, useRef, useState } from "react";
import type { RendererContract } from "@/lib/contract/types";
import type { MotionContract, CameraKeyframe } from "@/lib/motion/MotionContract";
import { computeLayout } from "@/lib/layout";
import type { PositionedNode } from "@/lib/layout";
import { computeMotionFrame } from "@/lib/motion/BeatAnimator";
import { composeBackground, composeBranding, chooseCaptionPlacement, truncateForCaption } from "@/lib/motion/SceneComposer";
import { layoutContextAroundStory } from "@/lib/motion/contextLayout";
import { sceneStateForTime, isCaptureReady, freezeLayout, positionsForRender, interactionsAllowed, type SceneState, type CaptureReadiness, type LayoutFreezeState, NOT_READY, LAYOUT_UNFROZEN } from "@/lib/motion/CaptureController";
import { resolutionFor } from "@/lib/motion/formats";
import { occupancyForKeyframe, positionsForOccupancy } from "@/lib/motion/occupancy";
import { semanticGroupTokens, canvasTokens } from "@/lib/theme/tokens";
import { StoryCaption } from "./StoryCaption";
import { BrandingOverlay } from "./BrandingOverlay";
import { CameraOverlay } from "./CameraOverlay";

export interface MotionPreviewHandle {
  seek: (tMs: number) => void;
  play: () => void;
  pause: () => void;
  restart: () => void;
  getSceneState: () => SceneState;
  getReady: () => boolean;
}

export interface MotionPreviewProps {
  contract: RendererContract;
  motion: MotionContract;
  captureMode?: boolean;
  showDebugOverlay?: boolean;
  playbackSpeed?: number; // dev-only (spec section 89) — export always uses 1x internally
  onSceneState?: (state: SceneState) => void;
}

function currentCameraKeyframe(cameraPlan: CameraKeyframe[], tMs: number): CameraKeyframe | null {
  let active: CameraKeyframe | null = null;
  for (const kf of cameraPlan) {
    if (tMs >= kf.start_ms) active = kf;
  }
  return active ?? cameraPlan[0] ?? null;
}

const EASE: Record<string, (t: number) => number> = {
  linear: (t) => t,
  easeIn: (t) => t * t,
  easeOut: (t) => 1 - (1 - t) * (1 - t),
  easeInOut: (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2),
};

function interpolatedCamera(cameraPlan: CameraKeyframe[], tMs: number): { x: number; y: number; zoom: number } {
  const idx = cameraPlan.findIndex((kf) => tMs < kf.start_ms + kf.duration_ms);
  const kf = idx === -1 ? cameraPlan[cameraPlan.length - 1] : cameraPlan[idx];
  const prev = idx > 0 ? cameraPlan[idx - 1] : null;
  if (!kf) return { x: 0, y: 0, zoom: 1 };
  const from = prev ?? kf;
  const span = kf.duration_ms || 1;
  const progress = Math.min(Math.max((tMs - kf.start_ms) / span, 0), 1);
  const eased = (EASE[kf.easing] ?? EASE.easeInOut)(progress);
  return {
    x: from.x + (kf.x - from.x) * eased,
    y: from.y + (kf.y - from.y) * eased,
    zoom: from.zoom + (kf.zoom - from.zoom) * eased,
  };
}

/**
 * Motion Engine orchestrator component (spec sections 76 — "motion logic
 * should not live scattered in React components"). This component is the
 * thin rendering shell; ALL timeline/camera/reveal math is delegated to
 * the pure `lib/motion/*` modules so it stays deterministic and testable
 * without mounting React.
 *
 * V8.5 fix: the SVG `viewBox` now matches the OUTPUT format's aspect ratio
 * (was a fixed 1000x1000 square, which is why a 9:16 video letterboxed
 * into a small centered square with huge empty top/bottom bands — spec
 * V8.5 section 4/24). Real background-context nodes (spec V8.5 section 6)
 * are composed once here from the SAME store's actual Explore fixture via
 * `composeBackground`/`layoutContextAroundStory` — never fabricated.
 */
export const MotionPreview = forwardRef<MotionPreviewHandle, MotionPreviewProps>(function MotionPreview(
  { contract, motion, captureMode = false, showDebugOverlay = false, playbackSpeed = 1, onSceneState },
  ref
) {
  const story = contract.graph_story;
  const livePositions = useMemo(() => computeLayout(story.nodes, story.clusters, story.layout_hint), [story]);
  const [layoutFreeze, setLayoutFreeze] = useState<LayoutFreezeState>(LAYOUT_UNFROZEN);
  const [readiness, setReadiness] = useState<CaptureReadiness>(NOT_READY);
  const [tMs, setTMs] = useState(0);
  const [playing, setPlaying] = useState(false);
  const rafRef = useRef<number | null>(null);
  const lastTickRef = useRef<number | null>(null);

  const ready = isCaptureReady(readiness);

  useEffect(() => {
    let cancelled = false;
    setReadiness((r) => ({ ...r, layoutComputed: livePositions.length > 0 || story.nodes.length === 0, motionInitialized: motion.timeline.length > 0 }));
    if (typeof document !== "undefined" && "fonts" in document) {
      document.fonts.ready.then(() => {
        if (!cancelled) setReadiness((r) => ({ ...r, fontsLoaded: true }));
      });
    } else {
      setReadiness((r) => ({ ...r, fontsLoaded: true }));
    }
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [livePositions.length, motion.timeline.length]);

  useEffect(() => {
    if (captureMode && ready && !layoutFreeze.frozen) {
      setLayoutFreeze(freezeLayout(livePositions));
    }
  }, [captureMode, ready, layoutFreeze.frozen, livePositions]);

  const positions: PositionedNode[] = positionsForRender(layoutFreeze, livePositions);
  const positionById = useMemo(() => new Map(positions.map((p) => [p.id, p])), [positions]);

  const sceneState = sceneStateForTime(tMs, motion.timeline, motion.duration_ms, ready);
  useEffect(() => {
    onSceneState?.(sceneState);
  }, [sceneState, onSceneState]);

  const frame = useMemo(() => computeMotionFrame(motion.timeline, tMs), [motion.timeline, tMs]);
  const camera = useMemo(() => interpolatedCamera(motion.camera_plan, tMs), [motion.camera_plan, tMs]);
  const activeKeyframe = useMemo(() => currentCameraKeyframe(motion.camera_plan, tMs), [motion.camera_plan, tMs]);
  const resolution = resolutionFor(motion.format);
  const aspect = resolution.w / resolution.h;

  // Real background network (spec V8.5 sections 6-7, 28-29) — sourced
  // from the same store's actual Explore fixture, never fabricated.
  const background = useMemo(
    () => composeBackground(motion.background_mode, motion.density_mode, contract.store, motion.context.max_context_nodes),
    [motion.background_mode, motion.density_mode, contract.store, motion.context.max_context_nodes]
  );
  const contextPositions = useMemo(
    () => (background.context ? layoutContextAroundStory(background.context, positions, aspect) : []),
    [background.context, positions, aspect]
  );
  const contextPositionById = useMemo(() => new Map(contextPositions.map((p) => [p.id, p])), [contextPositions]);

  useEffect(() => {
    if (background.fellBack && background.fallbackReason) {
      // eslint-disable-next-line no-console
      console.warn(`[motion] background fallback: ${background.fallbackReason}`);
    }
  }, [background.fellBack, background.fallbackReason]);

  const branding = useMemo(
    () => composeBranding(motion.branding.mode, contract.store, motion.branding.domain_visibility),
    [motion.branding.mode, motion.branding.domain_visibility, contract.store]
  );
  const captionPlacement = chooseCaptionPlacement(motion.headline_position, background.context?.nodes.length ?? 0);

  useEffect(() => {
    if (!playing) {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      lastTickRef.current = null;
      return;
    }
    const tick = (now: number) => {
      if (lastTickRef.current == null) lastTickRef.current = now;
      const delta = (now - lastTickRef.current) * playbackSpeed;
      lastTickRef.current = now;
      setTMs((prev) => {
        const next = prev + delta;
        if (next >= motion.duration_ms) {
          setPlaying(false);
          return motion.duration_ms;
        }
        return next;
      });
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
    };
  }, [playing, playbackSpeed, motion.duration_ms]);

  useImperativeHandle(ref, () => ({
    seek: (t: number) => {
      setPlaying(false);
      setTMs(Math.min(Math.max(t, 0), motion.duration_ms));
    },
    play: () => setPlaying(true),
    pause: () => setPlaying(false),
    restart: () => {
      setPlaying(false);
      setTMs(0);
    },
    getSceneState: () => sceneState,
    getReady: () => ready,
  }));

  useEffect(() => {
    if (!captureMode || typeof window === "undefined") return;
    (window as unknown as Record<string, unknown>).__motionCapture = {
      seek: (t: number) => setTMs(Math.min(Math.max(t, 0), motion.duration_ms)),
      isReady: () => ready,
      durationMs: motion.duration_ms,
    };
    return () => {
      delete (window as unknown as Record<string, unknown>).__motionCapture;
    };
  }, [captureMode, ready, motion.duration_ms]);

  const interactive = interactionsAllowed(captureMode);

  // Aspect-correct viewBox (V8.5 fix — was a fixed 1000x1000 square that
  // letterboxed portrait formats into a small centered square).
  const viewBoxH = 1000;
  const viewBoxW = viewBoxH * aspect;

  const headline = contract.headline;
  const captionText = frame.activeEvent && (frame.activeEvent.type === "HEADLINE_REVEAL" || frame.activeEvent.type === "FINAL_HOLD" || frame.activeEvent.type === "SCENE_OUTRO") ? headline : null;

  const occupancy = activeKeyframe
    ? occupancyForKeyframe(activeKeyframe, positionsForOccupancy(activeKeyframe, positionById, positions, contextPositions), aspect)
    : 0;

  return (
    <div
      data-motion-scene-state={sceneState}
      data-motion-ready={ready}
      data-graph-occupancy={occupancy.toFixed(2)}
      style={{
        position: "relative",
        width: "100%",
        aspectRatio: `${aspect}`,
        background: canvasTokens.canvas,
        overflow: "hidden",
        borderRadius: captureMode ? 0 : 8,
        border: captureMode ? "none" : `1px solid ${canvasTokens.border}`,
      }}
    >
      <svg width="100%" height="100%" style={{ position: "absolute", inset: 0 }} viewBox={`0 0 ${viewBoxW} ${viewBoxH}`} preserveAspectRatio="xMidYMid meet">
        <g transform={`translate(${viewBoxW / 2},${viewBoxH / 2}) scale(${camera.zoom}) translate(${-camera.x},${-camera.y})`}>
          {/* Context cluster labels (spec V8.5 section 27) — faint, reinforce the "real network" read. */}
          {background.context?.clusters.map((c) => {
            const memberPositions = c.node_ids.map((id) => contextPositionById.get(id)).filter((p): p is PositionedNode => !!p);
            if (memberPositions.length === 0) return null;
            const cx = memberPositions.reduce((s, p) => s + p.x, 0) / memberPositions.length;
            const minX = Math.min(...memberPositions.map((p) => p.x));
            const maxX = Math.max(...memberPositions.map((p) => p.x));
            const minY = Math.min(...memberPositions.map((p) => p.y));
            const maxY = Math.max(...memberPositions.map((p) => p.y));
            return (
              <g key={`ctx-cluster-${c.id}`} opacity={Math.min(0.72, background.opacity + 0.24)}>
                <rect
                  x={minX - 72}
                  y={minY - 58}
                  width={maxX - minX + 144}
                  height={maxY - minY + 116}
                  rx={10}
                  fill="none"
                  stroke={canvasTokens.border}
                  strokeWidth={1}
                  strokeDasharray="5 9"
                />
                <text x={cx} y={minY - 72} textAnchor="middle" fontSize={14} fill={canvasTokens.textMuted}>
                  {c.label}
                </text>
              </g>
            );
          })}

          {/* Context edges — subtle/medium tier (spec V8.5 section 17). */}
          {background.context?.edges.map((e) => {
            const from = contextPositionById.get(e.from);
            const to = contextPositionById.get(e.to);
            if (!from || !to) return null;
            const isImportant = (e.render?.importance ?? 0) >= 60;
            return (
              <line
                key={`ctx-edge-${e.id}`}
                x1={from.x}
                y1={from.y}
                x2={to.x}
                y2={to.y}
                stroke={canvasTokens.edgeMuted}
                strokeWidth={isImportant ? 1.35 : 0.95}
                opacity={isImportant ? Math.min(0.62, background.opacity + 0.2) : Math.min(0.5, background.opacity + 0.08)}
              />
            );
          })}

          {/* Context nodes — real, dimmed, ambient network (never fabricated). */}
          {background.context?.nodes.map((n) => {
            const p = contextPositionById.get(n.id);
            if (!p) return null;
            const token = n.render ? semanticGroupTokens[n.render.group] : semanticGroupTokens.CONTEXT;
            return (
              <g key={`ctx-${n.id}`} transform={`translate(${p.x},${p.y})`} opacity={Math.min(0.62, background.opacity + 0.1)}>
                <rect x={-43} y={-11} width={86} height={22} rx={4} fill={canvasTokens.surface} stroke={token.border} strokeWidth={0.8} />
                <text x={0} y={3.5} textAnchor="middle" fontSize={7} fill={canvasTokens.textMuted}>
                  {(n.render?.compact_label ?? n.label).slice(0, 16)}
                </text>
              </g>
            );
          })}

          {/* Story edges — the strongest visual tier, beat-driven reveal. */}
          {story.edges.map((e) => {
            const from = positionById.get(e.from);
            const to = positionById.get(e.to);
            const state = frame.edgeStates.get(e.id);
            if (!from || !to || !state || state.opacity <= 0) return null;
            return (
              <line
                key={e.id}
                x1={from.x}
                y1={from.y}
                x2={from.x + (to.x - from.x) * state.drawProgress}
                y2={from.y + (to.y - from.y) * state.drawProgress}
                stroke={canvasTokens.edgeStoryPath}
                strokeWidth={2.5}
                opacity={state.opacity}
              />
            );
          })}

          {/* Story nodes — small technical cards (spec V8.5 section 15). */}
          {story.nodes.map((n) => {
            const p = positionById.get(n.id);
            const state = frame.nodeStates.get(n.id);
            if (!p || !state || state.opacity <= 0) return null;
            const token = n.render ? semanticGroupTokens[n.render.group] : semanticGroupTokens.CONTEXT;
            return (
              <g key={n.id} transform={`translate(${p.x},${p.y + state.translateY}) scale(${state.scale})`} opacity={state.opacity}>
                <rect x={-52} y={-14} width={104} height={28} rx={4} fill={canvasTokens.surfaceElevated} stroke={token.border} strokeWidth={1.2} />
                <text x={0} y={4} textAnchor="middle" fontSize={8.8} fill={canvasTokens.textPrimary}>
                  {(n.render?.compact_label ?? n.label).slice(0, 18)}
                </text>
              </g>
            );
          })}
        </g>
      </svg>

      {showDebugOverlay && <CameraOverlay keyframe={activeKeyframe} sceneState={sceneState} tMs={tMs} durationMs={motion.duration_ms} occupancy={occupancy} />}

      {captionText && (
        <StoryCaption text={truncateForCaption(captionText)} placement={captionPlacement} safeZone={motion.safe_zone} />
      )}

      {branding.show && <BrandingOverlay branding={branding} safeZone={motion.safe_zone} mode={motion.branding.mode} />}

      {!interactive && <div data-interaction-frozen="true" style={{ position: "absolute", inset: 0, pointerEvents: "none" }} />}
    </div>
  );
});
