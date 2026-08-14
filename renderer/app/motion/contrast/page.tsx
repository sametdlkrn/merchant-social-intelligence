import { MotionWorkspace } from "@/components/motion/MotionWorkspace";

/** Stable motion regression route (spec section 78) — Luxeboutique CONTRAST, 1:1. */
export default function Page() {
  return <MotionWorkspace initialFixtureKey="contrast" initialFormat="1:1" showFixtureSwitcher={false} initialMotionPreset="ANALYTICAL" />;
}
