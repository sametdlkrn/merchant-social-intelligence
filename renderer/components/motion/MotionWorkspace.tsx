"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { FIXTURES, fixtureByKey } from "@/lib/fixtures";
import { buildMotionContractFull } from "@/lib/motion/MotionEngine";
import type { BackgroundMode, BrandingMode, DensityMode, SocialFormat } from "@/lib/motion/MotionContract";
import type { MotionPreset } from "@/lib/motion/MotionContract";
import { PLATFORM_PRESETS, type Platform } from "@/lib/motion/platformPresets";
import { exportGuard } from "@/lib/motion/exportGuard";
import { estimateRenderComplexity } from "@/lib/motion/complexityEstimator";
import { countMeaningfulCameraTransitions } from "@/lib/motion/CameraPlanner";
import { occupancyForKeyframe, peakOccupancy, positionsForOccupancy } from "@/lib/motion/occupancy";
import { runCaptureQualityGuard } from "@/lib/motion/qualityGuard";
import { MotionPreview, type MotionPreviewHandle } from "./MotionPreview";
import { TimelineControls } from "./TimelineControls";
import type { SceneState } from "@/lib/motion/CaptureController";
import { canvasTokens } from "@/lib/theme/tokens";

export interface MotionWorkspaceProps {
  initialFixtureKey?: string;
  initialFormat?: SocialFormat;
  lockedFormat?: boolean;
  showFixtureSwitcher?: boolean;
  initialMotionPreset?: MotionPreset;
}

const PLATFORMS: Platform[] = ["Instagram", "TikTok", "YouTubeShorts", "X", "LinkedIn"];
const FORMATS: SocialFormat[] = ["9:16", "4:5", "1:1", "16:9"];
const PRESETS: MotionPreset[] = ["CALM", "ANALYTICAL", "DENSE_INTELLIGENCE", "DENSE_RESEARCH"];
const BACKGROUNDS: BackgroundMode[] = ["STORY_ONLY", "LOCAL_NEIGHBORHOOD", "EXPLORE_CONTEXT"];
const DENSITIES: DensityMode[] = ["MINIMAL", "BALANCED", "DENSE"];
const BRANDINGS: BrandingMode[] = ["NONE", "MINIMAL", "STANDARD"];

export function MotionWorkspace({
  initialFixtureKey = "trust-gap",
  initialFormat = "9:16",
  lockedFormat = false,
  showFixtureSwitcher = true,
  initialMotionPreset,
}: MotionWorkspaceProps) {
  const [fixtureKey, setFixtureKey] = useState(initialFixtureKey);
  const [format, setFormat] = useState<SocialFormat>(initialFormat);
  const [platform, setPlatform] = useState<Platform | null>(null);
  const [preset, setPreset] = useState<MotionPreset>(initialMotionPreset ?? "DENSE_RESEARCH");
  const [background, setBackground] = useState<BackgroundMode | null>(null);
  const [density, setDensity] = useState<DensityMode | null>(null);
  const [branding, setBranding] = useState<BrandingMode>("MINIMAL");
  const [captureMode, setCaptureMode] = useState(false);
  const [devOverride, setDevOverride] = useState(false);
  const [tMs, setTMs] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [sceneState, setSceneState] = useState<SceneState>("PREPARING");

  const previewRef = useRef<MotionPreviewHandle>(null);

  // `?capture=1` lets the headless capture script (scripts/capture_video.mjs)
  // load a motion route directly into capture-ready UI state without a
  // manual checkbox click — dev/automation convenience only.
  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    if (params.get("capture") === "1") setCaptureMode(true);
  }, []);

  const entry = fixtureByKey(fixtureKey);
  const contract = entry?.contract;

  const effectiveFormat = platform ? PLATFORM_PRESETS[platform].format : format;

  const build = useMemo(() => {
    if (!contract) return null;
    return buildMotionContractFull(contract, {
      format: lockedFormat ? initialFormat : effectiveFormat,
      motionPreset: platform ? PLATFORM_PRESETS[platform].motionPreset : preset,
      backgroundMode: background ?? undefined,
      densityMode: density ?? undefined,
      brandingMode: platform ? PLATFORM_PRESETS[platform].brandingMode : branding,
      headlinePosition: platform ? PLATFORM_PRESETS[platform].captionPlacement : "TOP",
    });
  }, [contract, lockedFormat, initialFormat, effectiveFormat, platform, preset, background, density, branding]);
  const motion = build?.motion ?? null;

  const guard = contract ? exportGuard(contract.publishability.label, devOverride) : null;
  const complexity = motion
    ? estimateRenderComplexity({
        nodeCount: contract!.graph_story.nodes.length + build!.contextPositions.length,
        edgeCount: contract!.graph_story.edges.length,
        durationMs: motion.duration_ms,
        resolutionW: motion.capture.resolution_w,
        resolutionH: motion.capture.resolution_h,
        fps: motion.capture.fps,
      })
    : "LOW";

  const qualityMetrics = useMemo(() => {
    if (!motion || !build) return null;
    const aspect = motion.capture.resolution_w / motion.capture.resolution_h;
    const positionById = new Map(build.storyPositions.map((p) => [p.id, p]));
    const occupancies = motion.camera_plan.map((kf) =>
      occupancyForKeyframe(kf, positionsForOccupancy(kf, positionById, build.storyPositions, build.contextPositions), aspect)
    );
    const meaningfulTransitions = countMeaningfulCameraTransitions(motion.camera_plan);
    const guardResult = runCaptureQualityGuard({
      durationMs: motion.duration_ms,
      fps: motion.capture.fps,
      graphOccupancy: peakOccupancy(occupancies),
      hasStoryPath: contract!.graph_story.story_path.length > 0,
      cameraKeyframeCount: meaningfulTransitions,
      isShortPreview: false,
    });
    return { peakOccupancy: peakOccupancy(occupancies), meaningfulTransitions, guardResult };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [motion, build, contract]);

  if (!contract || !motion || !build) {
    return <div style={{ padding: 24, color: canvasTokens.textSecondary }}>Fixture not found.</div>;
  }

  return (
    <div style={{ background: canvasTokens.canvas, minHeight: "100vh", padding: captureMode ? 0 : 20, color: canvasTokens.textPrimary, fontFamily: "system-ui, sans-serif" }}>
      {!captureMode && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginBottom: 14, fontSize: 12 }}>
          {showFixtureSwitcher && (
            <Select label="Fixture" value={fixtureKey} onChange={setFixtureKey} options={FIXTURES.map((f) => ({ value: f.key, label: f.label }))} />
          )}
          <Select label="Platform" value={platform ?? ""} onChange={(v) => setPlatform((v || null) as Platform | null)} options={[{ value: "", label: "(custom)" }, ...PLATFORMS.map((p) => ({ value: p, label: p }))]} />
          {!platform && <Select label="Format" value={format} onChange={(v) => setFormat(v as SocialFormat)} options={FORMATS.map((f) => ({ value: f, label: f }))} />}
          {!platform && <Select label="Motion preset" value={preset} onChange={(v) => setPreset(v as MotionPreset)} options={PRESETS.map((p) => ({ value: p, label: p }))} />}
          <Select label="Background" value={background ?? ""} onChange={(v) => setBackground((v || null) as BackgroundMode | null)} options={[{ value: "", label: "(preset default)" }, ...BACKGROUNDS.map((b) => ({ value: b, label: b }))]} />
          <Select label="Density" value={density ?? ""} onChange={(v) => setDensity((v || null) as DensityMode | null)} options={[{ value: "", label: "(preset default)" }, ...DENSITIES.map((d) => ({ value: d, label: d }))]} />
          {!platform && <Select label="Branding" value={branding} onChange={(v) => setBranding(v as BrandingMode)} options={BRANDINGS.map((b) => ({ value: b, label: b }))} />}
          <label style={{ display: "flex", alignItems: "center", gap: 4 }}>
            <input type="checkbox" checked={captureMode} onChange={(e) => setCaptureMode(e.target.checked)} /> Capture Mode
          </label>
        </div>
      )}

      <div style={{ maxWidth: effectiveFormat === "9:16" ? 380 : 640, margin: "0 auto" }}>
        <MotionPreview
          ref={previewRef}
          contract={contract}
          motion={motion}
          captureMode={captureMode}
          showDebugOverlay={!captureMode}
          playbackSpeed={speed}
          onSceneState={setSceneState}
        />
      </div>

      {!captureMode && (
        <div style={{ maxWidth: 640, margin: "14px auto 0" }}>
          <TimelineControls
            motion={motion}
            previewRef={previewRef}
            tMs={tMs}
            onScrub={setTMs}
            playing={playing}
            onPlayPause={() => {
              const next = !playing;
              setPlaying(next);
              if (next) previewRef.current?.play();
              else previewRef.current?.pause();
            }}
            speed={speed}
            onSpeedChange={setSpeed}
            showDebugger
          />

          <div style={{ marginTop: 14, fontSize: 12, color: canvasTokens.textSecondary, display: "flex", flexDirection: "column", gap: 6 }}>
            <div>Scene state: <strong style={{ color: canvasTokens.textPrimary }}>{sceneState}</strong></div>
            <div>Duration: <strong style={{ color: canvasTokens.textPrimary }}>{(motion.duration_ms / 1000).toFixed(1)}s</strong> @ <strong style={{ color: canvasTokens.textPrimary }}>{motion.capture.fps}fps</strong> · density <strong style={{ color: canvasTokens.textPrimary }}>{motion.density_mode}</strong> · background <strong style={{ color: canvasTokens.textPrimary }}>{motion.background_mode}</strong></div>
            {qualityMetrics && (
              <div>
                Peak graph occupancy: <strong style={{ color: canvasTokens.textPrimary }}>{(qualityMetrics.peakOccupancy * 100).toFixed(0)}%</strong> · meaningful camera transitions: <strong style={{ color: canvasTokens.textPrimary }}>{qualityMetrics.meaningfulTransitions}</strong>
              </div>
            )}
            {qualityMetrics && (
              <div>
                Capture quality guard: <strong style={{ color: qualityMetrics.guardResult.ok ? "#4fd3a0" : "#f2617a" }}>{qualityMetrics.guardResult.ok ? "PASS" : "FAIL"}</strong>
                {!qualityMetrics.guardResult.ok && (
                  <ul style={{ margin: "4px 0 0 16px" }}>
                    {qualityMetrics.guardResult.issues.map((issue) => (
                      <li key={issue}>{issue}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
            <div>Publishability: <strong style={{ color: canvasTokens.textPrimary }}>{contract.publishability.label}</strong></div>
            <div>
              Export guard: <strong style={{ color: guard?.allowed ? "#4fd3a0" : "#f2617a" }}>{guard?.allowed ? "ALLOWED" : "BLOCKED"}</strong> — {guard?.reason}
            </div>
            {guard?.requiresOverride && (
              <label style={{ display: "flex", alignItems: "center", gap: 4 }}>
                <input type="checkbox" checked={devOverride} onChange={(e) => setDevOverride(e.target.checked)} /> Dev export override
              </label>
            )}
            <div>Render complexity estimate: <strong style={{ color: canvasTokens.textPrimary }}>{complexity}</strong> (presentation-only, not an intelligence claim)</div>
            <div style={{ opacity: 0.7 }}>
              Real MP4 export runs outside the browser: <code>node renderer/scripts/capture_video.mjs --route=/motion/{fixtureKey} --format={motion.format} --preset={motion.motion_preset}</code>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Select({ label, value, onChange, options }: { label: string; value: string; onChange: (v: string) => void; options: { value: string; label: string }[] }) {
  return (
    <label style={{ display: "flex", flexDirection: "column", gap: 2 }}>
      <span style={{ color: canvasTokens.textMuted }}>{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)} style={{ background: canvasTokens.surfaceElevated, color: canvasTokens.textPrimary, border: `1px solid ${canvasTokens.border}`, borderRadius: 6, padding: "4px 6px" }}>
        {options.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>
    </label>
  );
}
