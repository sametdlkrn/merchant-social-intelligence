# Graph V7 — Explore Mode + High-Density Intelligence Network

## Part 1 — Pre-implementation report (spec section 70)

**1. V6 renderer mimarisi neydi?**
`renderer/` paketi (Next.js 14 + React 18 + TS + React Flow 11 + Zod +
Tailwind + Framer Motion): contract layer (`lib/contract/types.ts`,
`schema.ts`), tek seam adapter (`lib/adapters/rendererContractToFlow.ts`),
3 deterministik layout motoru (`lib/layout/`: layered/radial/clustered),
design token sistemi (`lib/theme/tokens.ts`), beat-driven story playback
(`lib/story/`), `render.group`'a göre bir düzine ince node component'i +
`BaseNode` shell, `IntelligenceEdge`/`StoryPathEdge`, `StoryGraph`
orchestrator + `GraphCanvas`/`GraphControls`/`GraphLegend`/`DebugDrawer`/
`NodeDetailPanel`/`PreviewFrame`, ve pipeline'dan üretilmiş 5 fixture.
Bu tur bu mimariye HİÇ dokunmadı — sadece üstüne ekledi.

**2. V7 öncesi bir renderer abstraction var mıydı?**
Hayır. `StoryGraph` doğrudan bir React component'ti, dışarıya `render`/
`fit`/`focusNode` gibi imperative bir arayüz sunmuyordu. Bu tur
`lib/renderer/GraphRenderer.ts`'te `GraphRendererHandle` arayüzünü
tanımladı (`fit`, `fitToNodes`, `focusNode`, `focusCluster`, `destroy?`)
ve hem `StoryGraph`'ı hem yeni `ExploreGraph`'ı `forwardRef` +
`useImperativeHandle` ile bu arayüzü sağlayacak şekilde uyarladı — spec'in
literal OOP-tarzı `interface GraphRenderer`'ının React'teki idiomatic
karşılığı. `test_renderer_abstraction` hem tip düzeyinde (mock obje arayüzü
sağlıyor mu) hem yapısal düzeyde (`$$typeof === react.forward_ref`) bunu
doğruluyor.

**3. React Flow performans sınırı neydi, ölçüldü mü?**
Evet — spec section 5-6 "önce ölç, gereksiz migration yapma" talimatına
uyularak, gerçek production build (`next start`) üzerinde Playwright ile
`/explore/dense` (200 node / 500 edge) rotasına karşı ölçüldü:

| Metrik | Sonuç |
|---|---|
| İlk yükleme (`networkidle`) | 1464 ms |
| 10 adımlık pan gesture | 718 ms |
| Wheel zoom gesture | 231 ms |

**4. Karar: React Flow'da kalmak mı, Sigma.js/WebGL'e geçmek mi?**
React Flow'da kalındı. 200 node/500 edge'de pan/zoom akıcı kaldı, ilk
yükleme kabul edilebilir sınırlarda; Sigma.js/WebGL migration'ı bu turun
kapsamı dışına alındı (spec section 69 zaten bunu net şekilde
istemiyordu). Karar ölçümle verildi, varsayımla değil.

**5. Contract değişiklikleri?**
V6'nın `RendererContract`/`RendererContractSchema`'sına DOKUNULMADI.
Bunun yerine tamamen ayrı, additive bir modül açıldı:
`lib/contract/exploreTypes.ts` + `lib/contract/exploreSchema.ts`
(`renderer_contract_version: "1.1"`, `view_mode: "EXPLORE"`, `scope`,
`clusters`, `metrics`, `layout_hint`, opsiyonel `story_ref`). Bu ayrım
bilinçli: bir STORY contract validation hatası hiçbir zaman Explore
path'i üzerinden yanlış raporlanamaz, ve tam tersi de geçerli — V6'da
aynı prensip zaten "ayrı validator" olarak doğrulanmıştı.

**6. Cluster stratejisi?**
Backend henüz gerçek bir Explore endpoint'i üretmediği için 12 taxonomy
anahtarlı (`CLUSTER_TAXONOMY`) sabit bir küme kataloğu tanımlandı; her
node bir `cluster_id`'ye sahip, cluster'lar `ClusterRegion` olarak arka
plan/başlık/sayı ile render ediliyor. Collapse/expand tamamen saf bir
fonksiyon olan `applyClusterCollapse`'ta yaşıyor — orijinal `contract.nodes`
/`edges` dizileri asla mutate edilmiyor, aggregate node
`render.visual_only = true` ile işaretleniyor ve hiçbir story/semantic
akışına beslenmiyor (`test_cluster_collapse`, `test_cluster_expand`
round-trip ile doğrulandı).

**7. Semantic zoom stratejisi?**
4 seviye (`OVERVIEW/CLUSTER/NODE/DETAIL`), React Flow'un kendi zoom
değerinden `zoomLevelFor()` ile bucket'lanıyor; her seviye
`displayRulesForLevel()` üzerinden ne gösterileceğini (cluster region mi,
tam kart mı, sadece chip mi) belirliyor — render storm'u önlemek için
düşük zoom'da tekil node'lar hiç render edilmiyor.

**8. Layout stratejisi?**
`lib/layout/exploreClusteredLayout.ts` — cluster'lar deterministik bir
grid'e (`columns = ceil(sqrt(clusterCount))`, en büyükten küçüğe
sıralı) yerleştiriliyor, her cluster içindeki node'lar phyllotaxis/
ayçiçeği spirali (`GOLDEN_ANGLE`, `radius = 46*sqrt(i+1)`) ile paketleniyor.
`Math.random()` YOK — aynı fixture her refresh'te birebir aynı
koordinatlara düşüyor (spec section 45'in "wildly different olmasın"
şartı).

**9. Performans riskleri ve önlemler?**
En büyük risk yoğun edge çizimiydi — çözüm: (a) varsayılan
`edgeDensityFilter = IMPORTANT` (spec section 15-17), (b) edge'ler
default olarak ASLA sürekli animasyonlu değil, sadece seçili path/story
path pulse alıyor (spec section 51-54), (c) collapse edilen cluster'lar
node sayısını agresif şekilde düşürüyor, (d) 1000+ node'da render'ı
kesmek yerine `TooLargeGraphWarning` gösteriliyor (spec section 61 —
kesinlikle truncate yok).

**10. Eklenen/değişen dosyalar?**
Tam liste Part 2'de. Özet: `lib/contract/explore*`, `lib/renderer/`,
`lib/explore/*` (10 modül), `lib/layout/exploreClusteredLayout.ts`,
`lib/adapters/exploreContractToFlow.ts`, `lib/story/reveal.ts` (V6'dan
saf fonksiyon extraction), `lib/fixtures/explore/*.json` + `exploreIndex.ts`,
`components/nodes/explore/*` (10 dosya), `components/edges/ExploreEdge.tsx`,
`components/graph/explore/*` (7 dosya), `components/graph/GraphWorkspace.tsx`,
`app/explore/*/page.tsx` (4 rota), 15 yeni test dosyası. Değişen dosyalar:
`components/graph/StoryGraph.tsx` (forwardRef + captureMode eklendi,
davranış aynı), `lib/story/useStoryPlayback.ts` (internal refactor,
davranış aynı), `app/page.tsx` (yeni `GraphWorkspace`'e yönlendirildi).
Backend'e (`app/`, `tests/`, `main.py`, `scripts/`) HİÇ dokunulmadı.

---

## Part 2 — What was built

### Explore Contract v1.1

`lib/contract/exploreTypes.ts` + `exploreSchema.ts`: `ExploreScope`
(merchant/category/market/global), `ExploreNode` (`cluster_id`,
opsiyonel `merchant`, `first_seen`/`last_seen`, `render.visual_only?`),
`ExploreEdge`, `ExploreCluster`, `ExploreLayoutHint`, `ExploreMetrics`,
`ExploreStoryRef` (Explore↔Story köprüsü — bir node/path gerçek bir V6
story fixture'ıyla eşleşiyorsa "View as Story" bunu kullanır).
`validateExploreContract()` `SCHEMA_INVALID`/`UNSUPPORTED_VERSION`
ayrımını STORY validator'ından tamamen bağımsız yapıyor.

### Renderer abstraction

`GraphRendererHandle` (`fit`, `fitToNodes`, `focusNode`, `focusCluster`,
`destroy?`), hem `StoryGraph` hem `ExploreGraph` tarafından
`forwardRef`/`useImperativeHandle` ile implemente edildi. Backend
contract'ı hiçbir belirli render teknolojisine bağlı değil.

### Explore mekanikleri (`lib/explore/`)

- **`clusterCollapse.ts`** — saf, reversible collapse/expand; aggregate
  node `visual_only=true`.
- **`semanticZoom.ts` + `zoomLevelContext.tsx`** — 4 seviyeli progressive
  disclosure.
- **`filters.ts`** — importance (all/top25/top10/critical, backend
  `render.importance` percentile'ına dayalı), semantic group toggle,
  source toggle (dev-only) — hepsi SADECE görünürlük, veri hiç silinmiyor.
- **`search.ts`** — label/source/semantic_type/merchant/cluster label
  substring arama.
- **`neighborhood.ts`** — 1/2/3-hop BFS (undirected).
- **`pathfinder.ts`** — directed BFS, yoksa undirected'a düşer; yeni bir
  semantic ilişki YARATMAZ, sadece var olan edge'leri vurgular.
- **`storyOverlay.ts`** — `story_ref`'ten path çözümü + `beatsForStoryPath`
  (V6'nın `build_story_beats` şeklini birebir yansıtıyor).
- **`captureMode.ts`** — `hideDevControls/hideToolbar/hideSelectionBorders`
  true, `showBranding/showHeadline` HER İKİ modda da true (spec 57).
- **`domainPrivacy.ts`** — SHOW/ANONYMIZE/HIDE_DOMAIN, varsayılan SHOW (dev).
- **`metrics.ts`** — frontend-computed degree/in/out-degree, her yerde
  "visual graph metric" olarak etiketli, asla bir Merchant Intelligence
  bulgusu gibi sunulmuyor.

### Cluster-first render + high-density fixtures

`lib/layout/exploreClusteredLayout.ts` deterministik phyllotaxis layout;
3 fixture Python generator'ıyla (`/tmp/gen_explore_fixtures.py`, teslimat
paketinin dışında, tek seferlik) üretildi:

| Fixture | Node | Edge | Cluster | İçerik |
|---|---|---|---|---|
| `merchant.json` | 42 | 100 | 9 | Tek gerçek merchant (soulfireclothing.com), PRODUCT/TRUST/CONVERSION/TECHNOLOGY/RISK/OPPORTUNITY/RECOMMENDATION + PATTERN |
| `category.json` | 103 | 260 | 11 | 10 gerçek domain, 3 paylaşılan pattern (media_rich_product_page/trust_gap/faq_benefits_media_combo) |
| `dense.json` | 200 | 500 | 14 | Tamamen `(DEMO_ONLY)` etiketli sentetik performans fixture'ı, `source: "fixture:dense_demo"` |

Hiçbir fixture var olmayan bir ilişkiyi uydurmuyor; `category.json`'daki
paylaşılan pattern eşleşmeleri V5/V6 test çıktılarında gözlemlenen gerçek
archetype'lara dayanıyor (örn. dromedairy.us → trust_gap).

### Yeni component'ler

`components/nodes/explore/*` (BaseExploreNode + 8 semantic tip +
ClusterAggregateNode + ClusterRegionNode), `components/edges/ExploreEdge.tsx`
(varsayılan animasyonsuz, sadece `__highlighted` pulse alır),
`components/graph/explore/` (`ExploreCanvas`, `ExploreGraph` orchestrator,
`ExploreToolbar`, `ExploreDetailDrawer` — Node Detail Drawer V2,
`PerformancePanel` — dev-only, `ExploreStates` — invalid/empty/too-large/
layout-failed/renderer-failed), `components/graph/GraphWorkspace.tsx` —
yeni üst seviye STORY/EXPLORE switcher (klavye kısayolları: 1/2/F/Esc/`/`,
input focus'ta devre dışı).

### Stable regression routes

`/explore/merchant`, `/explore/category`, `/explore/dense`,
`/explore/story-overlay` — her biri `GraphWorkspace`'i `lockedMode="EXPLORE"`
ile sabit bir fixture'a kilitliyor (story-overlay ayrıca
`autoShowStoryOverlay` geçiyor).

### Tests (`renderer/tests/`, Vitest — 92 test / 24 dosya, hepsi geçti)

15 yeni V7 dosyası spec section 62'deki TAM isim listesiyle birebir
eşleşiyor: `explore_contract_validation`, `view_mode_switch`,
`cluster_collapse`, `cluster_expand`, `semantic_zoom`, `node_filtering`,
`edge_density_filter`, `search_focus`, `node_neighborhood`, `path_finder`,
`story_overlay`, `story_playback_in_explore`, `renderer_abstraction`,
`high_density_fixture`, `capture_mode`.

```
 Test Files  24 passed (24)
      Tests  92 passed (92)
```

77 önceki V6 testi hâlâ değişmeden geçiyor — hiçbir regresyon yok.
`npx next build` 12 rotada 0 TypeScript hatasıyla temiz geçti (dev-only
`playwright-core` bağımlılığı ekran görüntüsü doğrulamasından sonra
kaldırıldı, temiz bağımlılık setiyle build+test tekrar doğrulandı).

### Görsel doğrulama (headless Chromium, production build, port 3910)

- **Merchant Explore**: 9 etiketli cluster region (PRODUCT·8, TRUST·8,
  CONVERSION·7, TECHNOLOGY·5, RISK·3, OPPORTUNITY·3, RECOMMENDATION·2,
  MERCHANT·1, PATTERN·1), CLUSTER seviyesinde compact chip etiketler,
  cluster-arası ince bağlantı çizgileri, minimal toolbar (Story/Explore,
  Capture Mode, Search, Fit, Filters, Clusters(9), Focus/Path, ALL/
  IMPORTANT/STORY_RELEVANT, Show Story Path, Minimap, disabled Time).
- **Category Explore**: 11 region (10 gerçek domain + 1 paylaşılan
  PATTERN) — spec section 66'nın istediği "cross-store pattern network"
  hissi görsel olarak doğrulandı.
- **Dense demo**: 14 "Demo Cluster N (DEMO_ONLY)" region grid'i, pan/zoom
  sonrası da bozulmadan render ediliyor, DEMO_ONLY etiketi her node'da
  görünür durumda.
- **Story overlay**: "Hide Story Path" aktifken ağ dimleniyor, PRODUCT
  cluster'ındaki story path (Rich Product Content → 23 Gallery Images →
  12 Benefits Listed) parlak/animasyonlu kalıyor, playback transport
  (◀ Play ▶ Restart, 2/2) çalışır durumda.

### Backend regression check

Bu tur backend'e (`app/`, `tests/`, config) hiçbir dosya dokunulmadı.
Tekrar çalıştırıldı: **238/238 passing**, V6 baseline'ıyla birebir aynı.

---

## Success criteria (spec section 71/73)

| # | Kriter | Durum |
|---|---|---|
| 1 | STORY/EXPLORE toggle | ✅ `GraphWorkspace`, klavye kısayolu 1/2 |
| 2 | Yoğun graph (150-200+ node) | ✅ 3 fixture, dense 200/500 |
| 3 | Cluster region'lar | ✅ `ClusterRegionNode`, 9/11/14 region |
| 4 | Cluster collapse/expand | ✅ saf fonksiyon, aggregate `visual_only=true` |
| 5 | Semantic zoom (4 seviye) | ✅ `zoomLevelFor`/`displayRulesForLevel` |
| 6 | Search | ✅ label/source/type/merchant/cluster |
| 7 | Node focus + 1-hop neighborhood | ✅ varsayılan 1-hop, 2/3-hop opsiyonel |
| 8 | Path finder | ✅ directed→undirected BFS fallback, yeni claim üretmez |
| 9 | Importance filter | ✅ pure visibility, veri silinmiyor |
| 10 | Semantic/source filtreler | ✅ group + dev-only source toggle |
| 11 | Edge density filter | ✅ ALL/IMPORTANT(default)/STORY_RELEVANT |
| 12 | Story overlay | ✅ dimming + path highlight |
| 13 | Story playback Explore içinde | ✅ aynı `computeRevealedNodeIds`/`EdgeIds` V6 ile paylaşılıyor |
| 14 | Fit Graph / Fit Story | ✅ `GraphRendererHandle.fit`/`fitToNodes` |
| 15 | Capture mode | ✅ dev chrome gizlenir, branding/headline kalır |
| 16 | Merchant + Category demo | ✅ 42/100/9 ve 103/260/11 |
| 17 | V6 mimarisi bozulmadı | ✅ 77 eski test hâlâ yeşil, `StoryGraph` davranışı değişmedi |

## Explicitly not built this round (spec section 69)

Sosyal medya paylaşım API'si, otonom yayınlama, Meta Ads scraping
değişikliği, StoreRadar/StoreDoctor/Blueprint rewrite, LLM entegrasyonu,
Neo4j migration, recommendation logic değişikliği, image/video generation,
Sigma.js/WebGL migration (ölçüldü, gerekmediği kanıtlandı), gerçek Explore
backend endpoint'i (V7 tamamen fixture üzerinde çalışıyor).
