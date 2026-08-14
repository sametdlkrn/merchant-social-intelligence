import { MotionWorkspace } from "@/components/motion/MotionWorkspace";

/**
 * Stable motion regression route (spec section 78) — dense-network
 * showcase: a real story (Soulfire PATTERN) rendered with soulfireclothing.com's
 * OWN real Explore fixture (`merchant.json`, 42 nodes/9 clusters) as the
 * ambient background network, 16:9, `DENSE_RESEARCH` preset (V8.5 section
 * 30's default showcase preset).
 */
export default function Page() {
  return (
    <MotionWorkspace
      initialFixtureKey="pattern"
      initialFormat="16:9"
      showFixtureSwitcher={false}
      initialMotionPreset="DENSE_RESEARCH"
    />
  );
}
