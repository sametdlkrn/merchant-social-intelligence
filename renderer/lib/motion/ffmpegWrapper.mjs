// ffmpeg wrapper (spec section 51) — deliberately plain ESM JS, not TS: it
// is a Node-only capture-time tool (invoked by scripts/capture_video.mjs),
// never imported by any React component or bundled into the browser build.
//
// Kept as its own module so the command construction is unit-testable
// (`buildFfmpegArgs`) without actually spawning a process, and so the
// spawn call itself always uses execFile with an argv ARRAY — never a
// shell string — to avoid command injection from any fixture-derived path.

import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { rm, mkdtemp } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve, sep } from "node:path";

const execFileAsync = promisify(execFile);

/**
 * Pure: builds the ffmpeg argv for encoding a numbered PNG frame sequence
 * into an H.264 MP4 (spec sections 53-54 — MP4/H.264, target resolution
 * rendered directly, no upscale pass).
 */
export function buildFfmpegArgs({ framesDir, pattern = "frame_%05d.png", fps, width, height, outputPath }) {
  if (!framesDir || !outputPath) throw new Error("framesDir and outputPath are required");
  if (!fps || fps <= 0) throw new Error("fps must be positive");
  return [
    "-y",
    "-framerate", String(fps),
    "-i", join(framesDir, pattern),
    "-vf", `scale=${width}:${height}:flags=lanczos`,
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-movflags", "+faststart",
    outputPath,
  ];
}

export async function encodeFramesToMp4(opts) {
  const args = buildFfmpegArgs(opts);
  try {
    const { stdout, stderr } = await execFileAsync("ffmpeg", args, { maxBuffer: 1024 * 1024 * 64 });
    return { ok: true, stdout, stderr };
  } catch (err) {
    return { ok: false, error: err instanceof Error ? err.message : String(err) };
  }
}

export async function makeCaptureTempDir(prefix = "mi-motion-capture-") {
  return mkdtemp(join(tmpdir(), prefix));
}

/** Cleanup guard (spec section 64): only ever deletes a directory that is
 * actually inside the OS temp dir, so a bad path can never remove
 * something outside the intended scratch space. */
export async function cleanupCaptureTempDir(dir) {
  const resolved = resolve(dir);
  const tmpRoot = resolve(tmpdir());
  if (!resolved.startsWith(tmpRoot + sep) && resolved !== tmpRoot) {
    throw new Error(`Refusing to clean up a directory outside the OS temp root: ${resolved}`);
  }
  await rm(resolved, { recursive: true, force: true });
}
