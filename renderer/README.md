# Merchant Intelligence — Interactive Intelligence Graph Renderer (V6)

The first real visual layer for the Graph Storyteller pipeline. Reads the
backend's V5 renderer contract (`nodes`, `edges`, `story_path`,
`story_beats`, `clusters`, `layout_hint`, render metadata, headline/hook)
and renders it as a dark, technical, node/edge intelligence graph — with
zoom/pan, hover/select, animated story-beat playback, and a story-path
highlight. It infers nothing: direction, grouping, importance, depth and
ordering all come from the contract.

## Stack

Next.js 14 (App Router) + React 18 + TypeScript + React Flow 11, Zod for
runtime contract validation, Tailwind for styling tokens, Framer Motion for
node reveal transitions. Vitest for unit tests.

## Run it

```bash
npm install
npm run dev      # http://localhost:3000 — fixture switcher visible (dev only)
npm run build    # production build
npm test         # vitest — 30 tests across 9 files
```

Stable fixture routes for visual regression (no switcher, fixed data):
`/trust-gap`, `/pattern`, `/contrast`, `/strength`.

## Architecture

```
backend renderer contract (JSON)
        │  lib/contract/schema.ts  — Zod validation + version check
        ▼
lib/adapters/rendererContractToFlow.ts   — pure contract → React Flow nodes/edges
        │
        ▼
lib/layout/*                              — layered / radial / clustered (layout_hint driven)
        │
        ▼
components/graph/StoryGraph.tsx           — playback + hover/select state, merges onto flow data
        │
        ▼
components/graph/GraphCanvas.tsx (React Flow) + components/nodes/* + components/edges/*
```

Only `lib/adapters/rendererContractToFlow.ts` and `components/graph/GraphCanvas.tsx`
know about React Flow specifically — swapping renderers later (Sigma.js,
Cytoscape, WebGL) means replacing those two, not the contract/layout/story
layers.

## Directory guide

- `lib/contract/` — TypeScript types mirroring the backend contract 1:1, and the Zod schema/validator.
- `lib/adapters/` — the one seam between contract JSON and React Flow's node/edge shape.
- `lib/layout/` — deterministic layered/radial/clustered layout engines (no coordinates come from the backend).
- `lib/story/` — beat timing constants, the `useStoryPlayback` hook, `prefers-reduced-motion` handling, debug-mode context.
- `lib/theme/` — the one place design tokens (colors, importance tiers, density, edge line styles) live.
- `lib/fixtures/` — 5 real pipeline outputs (generated from the Python backend with isolated per-store history), used for dev fixture switching and as frontend regression fixtures.
- `components/graph/` — screen-level composition: header, canvas wrapper, controls, legend, debug drawer, node detail panel, preview-ratio frame, fixture switcher (dev-only).
- `components/nodes/`, `components/edges/` — one component per backend `render.group` / edge role, all built on a shared `BaseNode` card so they read as one system.

## What this round does NOT include

PNG/MP4/GIF export, social publishing, image/video generation, Neo4j,
LLM calls, Meta Ads, a new crawler, or any change to backend semantic
logic. This is a read-only rendering layer — it never sends a write
request to the backend.
