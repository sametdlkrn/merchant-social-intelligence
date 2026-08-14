# Graph V6 — Interactive Intelligence Graph Renderer

## Part 1 — Pre-implementation report (spec section 59)

**1. Mevcut frontend var mıydı?**
Hayır. `merchant-social-intelligence` V1-V5 tamamen bir Python backend'ti
(FastAPI yok, sadece pipeline + `main.py` / `scripts/sample_run.py` +
`exports/*.json,*.md`). Bu turda `renderer/` adında yeni, ayrı bir paket
oluşturuldu; backend'e (`app/`, `tests/`, config, exports) hiçbir dosya
eklenmedi veya değiştirilmedi.

**2. V5 renderer contract nerede tanımlı?**
`app/content/renderer_contract.py::build_renderer_contract(sanitized)` —
zaten sanitize edilmiş bir `dict` alıp spec section 29'daki tam JSON
şeklini üretiyor (`renderer_contract_version`, `store`, `view_mode`,
`graph_story{nodes,edges,story_path,story_beats,clusters,layout_hint}`,
`scores`, `publishability`, ...). Şema/tipler `app/schemas/insight.py`
içindeki `RenderNodeMeta`, `RenderEdgeMeta`, `StoryBeat`, `StoryCluster`,
`LayoutHint`, `RENDERER_CONTRACT_VERSION = "1.0"` sabitine dayanıyor.

**3. Hangi framework?**
Next.js 14 (App Router) + React 18 + TypeScript, spec'in önerdiği gibi.

**4. React Flow gerekçesi?**
Custom node/edge component desteği, yerleşik zoom/pan/fitView,
`onNodeClick`/`onNodeMouseEnter` gibi olay kancaları ve hızlı MVP süresi
sağlıyor — hepsi spec'in istediği (custom cards, hover/select, zoom/pan,
animated story-path edge, fitView) ile birebir örtüşüyor. Sigma.js /
Cytoscape / WebGL bu turda eklenmedi (spec section 2), ama React Flow'a
sadece iki dosyada bağımlılık var (`lib/adapters/rendererContractToFlow.ts`,
`components/graph/GraphCanvas.tsx`) — renderer değişirse geri kalan katman
(contract, layout, story playback, theme) aynı kalır.

**5. Adapter mimarisi?**
`rendererContractToFlow(contract): {nodes, edges}` — SADECE contract'ı
okur, hiçbir semantik çıkarım yapmaz. Direction `from`→`source`,
`to`→`target` birebir kopyalanır; node tipi `render.group`'tan; layout
`lib/layout/computeLayout()`'tan (contract'ın `layout_hint`'i +
`render.depth`/`render.importance`'ından) gelir. Adapter'ın çıktısı saf
veri (`Node<FlowNodeData>[]`, `Edge<FlowEdgeData>[]`) — hiçbir React state
veya interaction mantığı içermez; playback/hover/selection state'i
`StoryGraph.tsx` ayrı bir katmanda bu çıktının üstüne bindirir.

**6. Layout yaklaşımı?**
Üç deterministik, coordinate'i backend'den değil kendi hesaplayan motor:
`layeredLayout` (depth → X ekseni, importance → Y sıralaması — V6 MVP'nin
ana modu, LR), `radialLayout` (en yüksek importance'lı node merkez, kalan
node'lar çevresine eşit açıyla dağıtılır), `clusteredLayout` (her
`cluster` kendi sütunu, cluster dışı node'lar altta ayrı bir sırada).
`lib/layout/index.ts::computeLayout()` `layout_hint.mode`'a göre bunlardan
birine yönlendirir, bilinmeyen mode'da `layered`'a düşer.

**7. Animation controller yaklaşımı?**
`lib/story/useStoryPlayback(beats, edges)` hook'u: `beatIndex` state'i,
`play/pause/restart/next/previous`, `revealedNodeIds`/`revealedEdgeIds`
(kümülatif — bir edge sadece HER İKİ ucu da açığa çıktıktan sonra görünür
olur). Varsayılan görünüm TAM AÇIK graf (spec section 60 "çalışan bir
local demo" gereksinimini karşılamak için) — `Restart` her şeyi gizler,
`Play` baştan yeniden oynatır. Süreler `lib/story/timing.ts`'te tek
merkezi sabit (`STORY_TIMING`), component içine dağıtılmadı.
`prefers-reduced-motion` açıkken `play()` direkt son duruma atlar.

**8. Değiştirilen/eklenen dosyalar?**
Sadece `renderer/` altında YENİ dosyalar — backend'e (`app/`, `tests/`,
`main.py`, `scripts/`, `README.md` hariç) hiçbir dokunuş yok. `README.md`'ye
V6 bölümü eklendi (V5 bölümü korunarak). Tam dosya listesi Part 2'de.

**9. Regresyon riskleri?**
Sıfıra yakın: renderer backend'i import etmiyor, backend'e write
göndermiyor (spec section 57), backend testleri (`tests/test_*.py`, 238
test) hiç dokunulmadı ve bu turda tekrar çalıştırılıp yeşil olduğu
doğrulandı. Tek "bağlantı" noktası `renderer/lib/fixtures/*.json` —
bunlar backend pipeline'ından ÜRETİLDİ (elle yazılmadı), yani şema kayması
olursa fixture'lar da onunla birlikte bayat kalır; ama mevcut V5
contract'ı hiç değiştirmedik, sadece tükettik.

---

## Part 2 — What was built

### New package: `renderer/`

Next.js 14 + React 18 + TypeScript + React Flow 11 + Zod + Tailwind +
Framer Motion. Full structure and architecture diagram in
`renderer/README.md`.

Highlights:

- **Contract layer** (`lib/contract/types.ts`, `lib/contract/schema.ts`) —
  TypeScript mirror of the Python contract + Zod runtime validation +
  version check, returning a typed `ContractValidationResult` (`ok` /
  `SCHEMA_INVALID` / `UNSUPPORTED_VERSION`).
- **Adapter** (`lib/adapters/rendererContractToFlow.ts`) — the single seam
  to React Flow; edge `source`/`target` are copied verbatim from `from`/`to`.
- **Layout engines** (`lib/layout/`) — layered (MVP default, LR), radial,
  clustered; dispatched by `layout_hint.mode`.
- **Design tokens** (`lib/theme/tokens.ts`) — canvas/surface/border/text
  colors, per-`render.group` accent tokens, `importanceTier()` mapping
  (90-100 primary / 70-89 strong / 40-69 normal / 0-39 subtle), density
  tokens, per-relation line-style tokens (width/dash, not just color).
- **Story playback** (`lib/story/`) — beat-driven reveal, timing
  constants, reduced-motion support, dev-only debug-mode context.
- **Nodes** (`components/nodes/`) — one thin component per `render.group`
  (`EvidenceNode`, `StrengthNode`, `WeaknessNode`, `PatternNode`,
  `RiskNode`, `OpportunityNode`, `RecommendationNode`, `ContextNode`,
  `InsightNode` for OBSERVATION, `StoreNode`), all built on a shared
  `BaseNode` intelligence-card shell.
- **Edges** (`components/edges/`) — `IntelligenceEdge` (default,
  relation-driven line style) and `StoryPathEdge` (accent stroke, glow,
  animated dash for the highlighted narrative thread).
- **Screen composition** (`components/graph/`) — `StoryHeader` (headline/
  hook/archetype/publishability badge), `StoryGraph` (owns playback/
  hover/selection state), `GraphCanvas` (React Flow wrapper, dark dotted
  background), `GraphControls` (zoom/fit-all/fit-story/playback
  transport/density readout/debug toggle), `GraphLegend` (collapsed by
  default), `DebugDrawer` (collapsed score panel), `NodeDetailPanel`
  (click-to-inspect), `PreviewFrame` (16:9 / 1:1 / 4:5 / 9:16 / full
  preview-only frame — no export pipeline yet), `FixtureSwitcher`
  (dev-only).
- **Fixtures** (`lib/fixtures/`) — 5 renderer-contract JSON files
  generated directly from the real Python pipeline with an isolated
  per-store history (not hand-authored), covering TRUST_GAP (Dromedairy),
  PATTERN (Soulfire), CONTRAST (Luxeboutique), STRENGTH_PROOF (a
  high-trust/low-social fixture), and OBSERVATION_ONLY (Storefrontnorth —
  zero-node story).
- **Stable regression routes** — `/trust-gap`, `/pattern`, `/contrast`,
  `/strength` each render one fixed fixture (no switcher) for repeatable
  screenshots.

### Tests (`renderer/tests/`, Vitest — 30 tests / 9 files, all passing)

`test_contract_validation`, `test_unsupported_contract_version` (both in
`contract_validation.test.ts`), `test_renderer_adapter`,
`test_edge_direction`, `test_story_path_highlighting`,
`test_story_beat_order`, `test_layout_depth_mapping`,
`test_node_importance_mapping`, `test_cluster_mapping`, `test_empty_state`.

```
 Test Files  9 passed (9)
      Tests  30 passed (30)
```

`npm run build` also passes cleanly (Next.js production build + full
TypeScript typecheck, 0 errors) and was verified against all 4 stable
fixture routes with real screenshots (dark canvas, node cards, edges with
labels, story-path glow, header/hook/badges, legend, controls all
rendering as designed).

### Visual verification (headless Chromium screenshots)

All 4 required fixtures were rendered and visually inspected:

- **TRUST_GAP** (Dromedairy): "No Refund Policy" + "No Shipping Policy"
  evidence cards both flow via glowing `SUPPORTS` edges into "Weak Trust
  Layer" — exact shape the spec asked for in section 36.
- **PATTERN** (Soulfire): "Rich Product Content" → `SUPPORTS` → "Strong
  Product Page", matching spec section 37.
- **CONTRAST** (Luxeboutique): "Weak Trust Layer" and "Strong Product
  Page" opposed via a `CONTRASTS_WITH` edge.
- **STRENGTH_PROOF**: same shape as TRUST_GAP but STRENGTH-toned, with a
  "Not publishable" badge correctly shown (this fixture's
  `publishability.label` is `SKIP`).

Interactive behaviors verified in dev mode: fixture switcher, node click
→ detail panel (semantic type / source / confidence / derived /
evidence_refs), node hover, legend expand/collapse, Restart → Play
(reveal animation mid-flight captured mid-beat).

### Backend regression check

Re-ran the full Python suite after this round (renderer work touched zero
backend files): **238/238 passing**, unchanged from the V5 baseline.

---

## Success criteria (spec section 61)

| # | Criterion | Status |
|---|---|---|
| 1 | Edge direction never inverted | ✅ `from`→`source`, `to`→`target` copied verbatim; regression-tested (`test_edge_direction`) |
| 2 | Primary path/graph reflects backend importance/order | ✅ importance/depth/story_path all read, never recomputed |
| 3 | No frontend semantic inference | ✅ adapter only maps `render.group`→component type, no other inference |
| 4 | Story path visually distinct | ✅ `StoryPathEdge` (glow+animated dash) + node dimming outside hover focus |
| 5 | Animated reveal follows story_beats order | ✅ `useStoryPlayback`, beats consumed in given order, never re-sorted |
| 6 | Dark, technical, low-noise canvas | ✅ dotted dark canvas, minimal chrome, no MiniMap by default |
| 7 | Node cards, not circles, semantic-grouped | ✅ `BaseNode` + 10 group variants |
| 8 | Zoom/pan/fitView/Fit Story/hover/select/playback all work | ✅ verified via screenshots + interaction script |
| 9 | No production fake nodes; contract absence → visual absence | ✅ adapter renders exactly `graph_story.nodes/edges`, nothing more |
| 10 | Architecture supports future EXPLORE mode / renderer swap | ✅ `view_mode` read (STORY only wired), adapter/layout isolated behind two files |

## Explicitly not built this round (per spec section 47/58)

PNG/MP4/GIF export or screenshot automation, social publishing, Canva,
image/video generation, Neo4j, LLM integration, Meta Ads, a new crawler,
or any backend semantic/recommendation logic change.
