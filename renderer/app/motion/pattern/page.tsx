import { MotionWorkspace } from "@/components/motion/MotionWorkspace";

/** Stable motion regression route (spec section 78) — Soulfire PATTERN, 9:16, DENSE_RESEARCH default (spec V8.5 section 32). */
export default function Page() {
  return <MotionWorkspace initialFixtureKey="pattern" initialFormat="9:16" showFixtureSwitcher={false} initialMotionPreset="DENSE_RESEARCH" />;
}
