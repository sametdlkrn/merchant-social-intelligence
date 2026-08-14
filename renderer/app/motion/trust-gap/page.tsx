import { MotionWorkspace } from "@/components/motion/MotionWorkspace";

/** Stable motion regression route (spec section 78) — Pulp/Dromedairy TRUST_GAP, 9:16, DENSE_RESEARCH default (spec V8.5 section 32). */
export default function Page() {
  return <MotionWorkspace initialFixtureKey="trust-gap" initialFormat="9:16" showFixtureSwitcher={false} initialMotionPreset="DENSE_RESEARCH" />;
}
