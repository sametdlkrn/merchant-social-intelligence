"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { GraphEdge, StoryBeat } from "@/lib/contract/types";
import { stepDelayForBeat } from "./timing";
import { computeRevealedEdgeIds, computeRevealedNodeIds } from "./reveal";

export interface StoryPlaybackState {
  beatIndex: number; // -1 = nothing revealed yet
  isPlaying: boolean;
  revealedNodeIds: Set<string>;
  revealedEdgeIds: Set<string>;
  currentBeat: StoryBeat | null;
  totalBeats: number;
  play: () => void;
  pause: () => void;
  restart: () => void;
  next: () => void;
  previous: () => void;
  reducedMotion: boolean;
}

function usePrefersReducedMotion(): boolean {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return;
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReduced(mq.matches);
    const handler = (e: MediaQueryListEvent) => setReduced(e.matches);
    mq.addEventListener?.("change", handler);
    return () => mq.removeEventListener?.("change", handler);
  }, []);
  return reduced;
}

/**
 * Drives story_beats playback (spec sections 21-25). Beats reveal nodes
 * cumulatively; edges reveal once BOTH their endpoints have appeared, so a
 * connection never "draws" to a node that isn't visible yet.
 */
export function useStoryPlayback(beats: StoryBeat[], edges: GraphEdge[]): StoryPlaybackState {
  const reducedMotion = usePrefersReducedMotion();
  // Default view is the FULLY REVEALED graph (spec section 60 — the graph
  // must render on load). Playback is an opt-in *replay* of the reveal:
  // "Restart" rewinds to nothing revealed, "Play" animates forward again.
  const [beatIndex, setBeatIndex] = useState(beats.length - 1);
  const [isPlaying, setIsPlaying] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearTimer = useCallback(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  useEffect(() => clearTimer, [clearTimer]);

  useEffect(() => {
    if (!isPlaying) return;
    if (beatIndex >= beats.length - 1) {
      setIsPlaying(false);
      return;
    }
    const beat = beats[beatIndex + 1];
    const delay = reducedMotion ? 40 : stepDelayForBeat(beat.type);
    timerRef.current = setTimeout(() => {
      setBeatIndex((i) => Math.min(i + 1, beats.length - 1));
    }, delay);
    return clearTimer;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isPlaying, beatIndex, beats, reducedMotion]);

  const play = useCallback(() => {
    if (beats.length === 0) return;
    if (reducedMotion) {
      // Reduced motion: skip straight to the fully-revealed end state.
      setBeatIndex(beats.length - 1);
      setIsPlaying(false);
      return;
    }
    setBeatIndex((i) => (i >= beats.length - 1 ? -1 : i)); // replay from the top if already fully revealed
    setIsPlaying(true);
  }, [beats.length, reducedMotion]);

  const pause = useCallback(() => setIsPlaying(false), []);

  const restart = useCallback(() => {
    clearTimer();
    setIsPlaying(false);
    setBeatIndex(-1);
  }, [clearTimer]);

  const next = useCallback(() => {
    clearTimer();
    setIsPlaying(false);
    setBeatIndex((i) => Math.min(i + 1, beats.length - 1));
  }, [beats.length, clearTimer]);

  const previous = useCallback(() => {
    clearTimer();
    setIsPlaying(false);
    setBeatIndex((i) => Math.max(i - 1, -1));
  }, [clearTimer]);

  const revealedNodeIds = useMemo(() => computeRevealedNodeIds(beatIndex, beats), [beatIndex, beats]);

  const revealedEdgeIds = useMemo(() => computeRevealedEdgeIds(revealedNodeIds, edges), [edges, revealedNodeIds]);

  return {
    beatIndex,
    isPlaying,
    revealedNodeIds,
    revealedEdgeIds,
    currentBeat: beatIndex >= 0 ? beats[beatIndex] ?? null : null,
    totalBeats: beats.length,
    play,
    pause,
    restart,
    next,
    previous,
    reducedMotion,
  };
}
