import { describe, expect, it } from "vitest";
import {
  initialRenderJobProgress,
  advanceRenderJob,
  cancelRenderJob,
  failRenderJob,
  InvalidRenderJobTransitionError,
} from "@/lib/motion/renderJob";

describe("test_video_render_job", () => {
  it("starts QUEUED and walks the full happy path to COMPLETED", () => {
    let job = initialRenderJobProgress(100);
    expect(job.state).toBe("QUEUED");
    job = advanceRenderJob(job, "PREPARING");
    job = advanceRenderJob(job, "CAPTURING");
    job = advanceRenderJob(job, "ENCODING", { framesCaptured: 100 });
    job = advanceRenderJob(job, "COMPLETED");
    expect(job.state).toBe("COMPLETED");
    expect(job.framesCaptured).toBe(100);
  });

  it("rejects an out-of-order transition (e.g. QUEUED -> ENCODING)", () => {
    const job = initialRenderJobProgress(10);
    expect(() => advanceRenderJob(job, "ENCODING")).toThrow(InvalidRenderJobTransitionError);
  });

  it("any state can move to FAILED, and FAILED/COMPLETED are terminal", () => {
    let job = initialRenderJobProgress(10);
    job = advanceRenderJob(job, "PREPARING");
    job = failRenderJob(job, "disk full");
    expect(job.state).toBe("FAILED");
    expect(job.error).toBe("disk full");
    expect(() => advanceRenderJob(job, "CAPTURING")).toThrow();
  });

  it("cancellation marks the job FAILED with a cancellation reason and stops further transitions", () => {
    let job = initialRenderJobProgress(50);
    job = advanceRenderJob(job, "PREPARING");
    job = advanceRenderJob(job, "CAPTURING", { framesCaptured: 12 });
    job = cancelRenderJob(job);
    expect(job.cancelled).toBe(true);
    expect(job.state).toBe("FAILED");
    expect(job.framesCaptured).toBe(12); // progress up to cancellation point is preserved
  });

  it("cancelling an already-completed job is a no-op", () => {
    let job = initialRenderJobProgress(10);
    job = advanceRenderJob(job, "PREPARING");
    job = advanceRenderJob(job, "CAPTURING");
    job = advanceRenderJob(job, "ENCODING");
    job = advanceRenderJob(job, "COMPLETED");
    const cancelled = cancelRenderJob(job);
    expect(cancelled.state).toBe("COMPLETED");
    expect(cancelled.cancelled).toBe(false);
  });
});
