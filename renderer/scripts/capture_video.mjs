#!/usr/bin/env node
// V8 Video Capture Strategy (spec sections 49-53): Playwright deterministic
// frame capture -> ffmpeg encode -> MP4. Chosen over MediaRecorder because
// it lets us drive the timeline via an explicit `seek(tMs)` call per frame
// (spec section 47 "deterministic playback") instead of depending on
// real-time animation + browser-recording timing, which is not
// bit-reproducible run to run.
//
// This is a dev/manual tool (spec section 61: "queue infrastructure kurma,
// local synchronous/asynchronous job yeterli"), not part of the Next.js
// app bundle. Run it against an already-running `next start`/`next dev`
// server:
//
//   node scripts/capture_video.mjs --route=/motion/trust-gap --format=9:16 \
//     --duration=6000 --fps=30 --out=../exports/video/pulpjuice_instagram_9x16.mp4
//
// Requires the `playwright-core` devDependency (added for this capture
// pipeline) and a system `ffmpeg` binary (present in this environment).

import { chromium } from "playwright-core";
import { mkdir, writeFile, rm } from "node:fs/promises";
import { existsSync } from "node:fs";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { encodeFramesToMp4, makeCaptureTempDir, cleanupCaptureTempDir } from "../lib/motion/ffmpegWrapper.mjs";

const __dirname = dirname(fileURLToPath(import.meta.url));

const RESOLUTIONS = {
  "9:16": { w: 1080, h: 1920 },
  "4:5": { w: 1080, h: 1350 },
  "1:1": { w: 1080, h: 1080 },
  "16:9": { w: 1920, h: 1080 },
};

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    const m = arg.match(/^--([^=]+)=(.*)$/);
    if (m) {
      out[m[1]] = m[2];
      continue;
    }
    const spaced = arg.match(/^--(.+)$/);
    if (spaced && argv[i + 1] && !argv[i + 1].startsWith("--")) {
      out[spaced[1]] = argv[i + 1];
      i += 1;
    }
  }
  return out;
}

// Production floor (spec V8.5 sections 3-4): a real export must never
// silently regress to a 5s/15fps "3 boxes and done" clip. `--shortPreview=1`
// is the ONLY way to go below these, and it's a debug-preview opt-in, not
// a default.
const MIN_SOCIAL_DURATION_MS = 10_000;
const MIN_PRODUCTION_FPS = 30;

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const route = args.route ?? "/motion/trust-gap";
  const format = args.format ?? "9:16";
  const shortPreview = args.shortPreview === "1" || args.shortPreview === "true";
  const fps = Number(args.fps ?? 30);
  const durationMs = Number(args.duration ?? (shortPreview ? 5000 : 12000));
  const baseUrl = args.baseUrl ?? "http://localhost:3910";
  const outPath = resolve(__dirname, "..", args.out ?? args.output ?? "../exports/video/demo_9x16.mp4");
  const resolution = RESOLUTIONS[format];
  if (!resolution) throw new Error(`Unknown format ${format}`);

  if (!shortPreview) {
    if (durationMs < MIN_SOCIAL_DURATION_MS) {
      throw new Error(
        `duration=${durationMs}ms is below the production minimum of ${MIN_SOCIAL_DURATION_MS}ms. Pass --shortPreview=1 for a debug-only short clip.`
      );
    }
    if (fps < MIN_PRODUCTION_FPS) {
      throw new Error(`fps=${fps} is below the production minimum of ${MIN_PRODUCTION_FPS}. 15fps is debug-preview only — pass --shortPreview=1 to allow it.`);
    }
  }

  const totalFrames = Math.max(Math.round((durationMs / 1000) * fps), 1);
  console.log(`[capture] route=${route} format=${format} fps=${fps} duration=${durationMs}ms frames=${totalFrames}${shortPreview ? " (SHORT PREVIEW — debug only)" : ""}`);

  const framesDir = await makeCaptureTempDir();
  let job = { state: "QUEUED", framesCaptured: 0, totalFrames };
  const executablePath = existsSync("/opt/pw-browsers/chromium-1194/chrome-linux/chrome")
    ? "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
    : undefined;
  const browser = await chromium.launch(executablePath ? { executablePath } : undefined);
  try {
    job.state = "PREPARING";
    const page = await browser.newPage({ viewport: { width: resolution.w, height: resolution.h }, deviceScaleFactor: 1 });
    await page.goto(`${baseUrl}${route}?capture=1`, { waitUntil: "networkidle" });

    // Wait for capture_ready (spec section 65) before the loop starts.
    await page.waitForFunction(() => {
      const hook = window.__motionCapture;
      return !!hook && hook.isReady();
    }, { timeout: 20000 });

    const target = await page.$('[data-motion-scene-state]');
    if (!target) throw new Error("Motion preview element not found — capture aborted");

    job.state = "CAPTURING";
    for (let i = 0; i < totalFrames; i++) {
      const tMs = Math.round((i / fps) * 1000);
      await page.evaluate((t) => window.__motionCapture.seek(t), tMs);
      // Let React commit + one paint settle before screenshotting — kept
      // short and fixed so total capture time stays deterministic-ish
      // without depending on real animation timing for the FRAME CONTENT
      // itself (frame content is fully determined by `seek`, this is only
      // a render-settle wait).
      await page.waitForTimeout(16);
      const framePath = join(framesDir, `frame_${String(i).padStart(5, "0")}.png`);
      await target.screenshot({ path: framePath });
      job.framesCaptured = i + 1;
      if (i % 10 === 0 || i === totalFrames - 1) {
        console.log(`[capture] frame ${i + 1}/${totalFrames}`);
      }
    }

    job.state = "ENCODING";
    await mkdir(dirname(outPath), { recursive: true });
    const result = await encodeFramesToMp4({ framesDir, fps, width: resolution.w, height: resolution.h, outputPath: outPath });
    if (!result.ok) throw new Error(`ffmpeg failed: ${result.error}`);

    job.state = "COMPLETED";
    console.log(`[capture] COMPLETED -> ${outPath}`);

    const metadata = {
      story_id: route,
      platform: args.platform ?? null,
      format,
      duration_ms: durationMs,
      fps,
      export_fps: fps,
      resolution: `${resolution.w}x${resolution.h}`,
      motion_contract_version: "1.0",
      short_preview: shortPreview,
    };
    const metaPath = outPath.replace(/\.mp4$/, ".json");
    await writeFile(metaPath, JSON.stringify(metadata, null, 2));
    console.log(`[capture] metadata -> ${metaPath}`);
  } catch (err) {
    job.state = "FAILED";
    console.error(`[capture] FAILED: ${err instanceof Error ? err.message : err}`);
    process.exitCode = 1;
  } finally {
    await browser.close();
    if (existsSync(framesDir)) await cleanupCaptureTempDir(framesDir);
  }
}

main();
