# Graph V8 — Motion Capture + Social Video Engine

## Part 1 — Pre-implementation report (spec section 96)

(Gönderilen özet mesajın genişletilmiş/kalıcı hâli.)

**1. V7 renderer mimarisi.** `renderer/` altında contract layer → adapter →
3 layout motoru → `StoryGraph`/`ExploreGraph` (`GraphRendererHandle` —
`forwardRef`/`useImperativeHandle`) → React Flow. V8 bu katmanlardan
HİÇBİRİNİ değiştirmedi; motion sistemi tamamen yeni `lib/motion/*` ve
`components/motion/*` altında, ayrı bir render yolu olarak yaşıyor.

**2. Story/Explore mode state.** `useStoryPlayback` (beat-index tabanlı)
ve `lib/story/reveal.ts` (`computeRevealedNodeIds/EdgeIds`) V6/V7'de
olduğu gibi duruyor. V8 bunlara dokunmadı; `lib/motion/TimelineBuilder.ts`
aynı `story_beats` verisini ayrı bir yoldan (ms bazlı motion timeline'a)
çeviriyor.

**3. Mevcut animasyon kontrolcüsü.** `useStoryPlayback` beat-index'i state
tutuyordu. V8 bunu ms-bazlı bir `MotionPreview` RAF döngüsüne genişletti
(`lib/motion/BeatAnimator.ts::computeMotionFrame(timeline, tMs)`), ama bu
saf/deterministik bir fonksiyon — component içine gömülü değil (spec
section 76).

**4. Capture mode (V7).** Sadece UI-hide config'i (`captureModeConfig`)
vardı, gerçek bir frame/video capture pipeline'ı yoktu. V8 bunu gerçek bir
capture'a çevirdi: `CaptureController.ts` (scene state machine + capture
readiness + layout/interaction freeze) + `scripts/capture_video.mjs`
(gerçek Playwright+ffmpeg capture).

**5. Video capture yaklaşımı — seçilen: Playwright screenshot burst +
ffmpeg (A).** Gerekçe: MotionPreview'in `window.__motionCapture.seek(tMs)`
hook'u üzerinden HER frame'i dışarıdan deterministik olarak sürebiliyoruz
— gerçek zamanlı animasyon/timer'a bağlı değil. MediaRecorder (B) tarayıcı
gerçek-zamanına bağlı, headless'ta ses/codec garantisi zayıf, ve
"aynı story + aynı preset → aynı video" (spec 47) garantisini vermek çok
daha zor. A seçeneği ayrıca SVG-vektör render sayesinde HİÇBİR upscale
olmadan doğrudan hedef çözünürlükte (1080x1920 vb.) screenshot alabiliyor
(spec section 53).

**6. ffmpeg gereksinimi.** Ortamda `ffmpeg 6.1.1` (libx264 dahil) hazır
kurulu — ek kurulum gerekmedi. `lib/motion/ffmpegWrapper.mjs` komut
argv'sini `execFile` ile (shell string YOK) çalıştırıyor, temp dizini
sadece OS temp kökü altındaysa siliyor (spec 51, 64).

**7. Motion contract tasarımı.** `lib/motion/MotionContract.ts` — spec
section 3'teki şekli birebir uyguluyor (`motion_contract_version: "1.0"`,
`source_renderer_contract_version`, `story_id`, `format`, `duration_ms`,
`camera_plan`, `timeline`, artı spec'in geri kalanında istenen
`background_mode`/`motion_preset`/`safe_zone`/`branding`/`capture`/`audio`
alanları). Renderer contract'a hiç dokunmadı — tamamen ayrı, additive.
`lib/motion/motionSchema.ts` STORY/EXPLORE validator'larından bağımsız
kendi `SCHEMA_INVALID`/`UNSUPPORTED_VERSION` ayrımını yapıyor.

**8. Camera planner yaklaşımı.** `CameraPlanner.ts::planCamera()` DOM'a
veya canlı bir ReactFlow instance'ına değil, `computeLayout()`'un
ürettiği deterministik `PositionedNode[]` koordinatlarına dayanıyor — bu
yüzden kamera planı tamamen saf/test edilebilir (spec 47).
`target_node_ids`'in bounding box'ını safe-zone'a göre fit ediyor,
event tipine göre `FIT_NODES/FOCUS_NODE/FOCUS_CLUSTER/PAN_PATH/ZOOM_OUT/
FINAL_OVERVIEW` modlarından birini seçiyor (spec 11-16).

**9. Safe zone yaklaşımı.** Format başına sabit yüzdesel padding tablosu
(`lib/motion/formats.ts::SAFE_ZONES`) — üst/alt/sağ bantlar, en agresif
9:16'da (platform UI + caption + aksiyon ikonları için). CameraPlanner
frame-fit hesabında bu padding'i kullanılabilir viewport'tan düşüyor.

**10. Değişen dosyalar.** SADECE yeni dosyalar: `lib/motion/*` (13
modül), `components/motion/*` (6 component), `app/motion/*` (4 rota),
`scripts/capture_video.mjs`, 11 yeni test dosyası, `exports/video/*`.
`package.json`'a `playwright-core` (capture pipeline'ının gerçek bir
parçası olduğu için bu turda KALICI olarak eklendi, V6/V7'deki gibi QA
sonrası kaldırılmadı) ve `capture:video` script'i eklendi. V6/V7
dosyalarının HİÇBİRİ değişmedi.

**11. Performans riskleri.** (a) Yoğun `EXPLORE_CONTEXT` arka planı
capture'da ağır olabilir → `SceneComposer.composeBackground()` 260
node'un üzerinde SESSİZCE değil, `fallbackReason` ile
`LOCAL_NEIGHBORHOOD`'a düşüyor ve `MotionPreview` bunu `console.warn` ile
logluyor (spec 81). (b) Frame-by-frame Playwright capture yüksek
çözünürlükte/uzun süreli video'da yavaş olabilir → demo'lar kısa tutuldu
(5-8s, 12-15fps) ve gerçek prod kullanımı için fps/süre CLI argümanları
configurable bırakıldı. (c) SVG tabanlı canvas React Flow'dan bağımsız
olduğu için capture sırasında React Flow'un kendi async viewport
settle'ını beklemeye gerek kalmadı — bu da capture'ı hem daha hızlı hem
daha deterministik yaptı.

---

## Part 2 — What was built

### Motion Contract v1.0 (`lib/motion/`)

`MotionContract.ts` (tipler), `motionSchema.ts` (Zod + versiyon
validasyonu), `MotionEngine.ts::buildMotionContract(contract, options)` —
TEK giriş noktası: var olan bir `RendererContract`'ı motion composition'a
çeviriyor, hiçbir yeni claim/pattern/ilişki/tavsiye/tanı üretmiyor (spec
section 2 — NO BACKEND STORY → NO GENERATED SOCIAL STORY).

### Motion engine modülleri

- **`TimelineBuilder.ts`** — `story_beats` → `MotionTimelineEvent[]`
  (spec 8-10 mapping tablosu: `EVIDENCE_REVEAL`→`EVIDENCE_REVEAL`,
  `CONNECTION_REVEAL`→`EDGE_REVEAL`, `PATTERN_FORMATION`→aynı, vb.), süre
  bütçesi `EVENT_WEIGHT` tablosuna göre orantılı dağıtılıyor, sıfır
  rastgelelik.
- **`CameraPlanner.ts`** — yukarıda açıklandı.
- **`BeatAnimator.ts`** — `computeMotionFrame(timeline, tMs)`: opacity/
  scale/translateY (node), opacity/drawProgress (edge) — kümülatif reveal
  (spec 18-19).
- **`SceneComposer.ts`** — arka plan (`STORY_ONLY`/`LOCAL_NEIGHBORHOOD`/
  `EXPLORE_CONTEXT`, spec 34-36, `lib/explore/neighborhood.ts`'i yeniden
  kullanıyor), branding (`domainPrivacy.ts`'i yeniden kullanıyor, spec
  87), dinamik caption placement (spec 27), text density guard (spec 26).
- **`CaptureController.ts`** — scene state machine (`IDLE/PREPARING/
  INTRO/PLAYING/HOLD/OUTRO/COMPLETE`, spec 75), capture readiness gate
  (spec 65), layout freeze (spec 66), interaction freeze (spec 67).
- **`renderJob.ts`** — `VideoRenderJob` state machine (`QUEUED→
  PREPARING→CAPTURING→ENCODING→COMPLETED/FAILED`, spec 61), cancellation
  (spec 63), failure safety (spec 64) — queue infrastructure YOK, local
  sync/async job.
- **`formats.ts` / `platformPresets.ts` / `motionPresets.ts` /
  `duration.ts` / `exportGuard.ts` / `complexityEstimator.ts`** — spec
  5, 7, 37-42, 70-71, 82'nin sabit/pure implementasyonları.
- **`ffmpegWrapper.mjs`** — Node-only, ayrı modül, güvenli `execFile`,
  temp dizin cleanup guard'ı.

### Motion component'leri (`components/motion/`)

`MotionPreview.tsx` — orkestratör; kendi hafif SVG tabanlı canvas'ını
render ediyor (React Flow DEĞİL — kamera hareketi tamamen motion engine
tarafından sürüldüğü için capture'ı deterministik tutmak adına bilinçli
bir tercih), `forwardRef` ile `seek/play/pause/restart` exposed ediyor,
capture modunda `window.__motionCapture` debug hook'unu açıyor.
`TimelineControls.tsx` — Play/Pause/Restart/Scrub/Next-Beat/Previous-Beat
+ dev-only playback speed (0.5x-2x) + read-only timeline şeridi + Motion
Contract Debugger drawer (spec 90). `StoryCaption.tsx`,
`BrandingOverlay.tsx`, `CameraOverlay.tsx` (dev debug). `MotionWorkspace.tsx`
— dev kontrol paneli (fixture/platform/format/preset/background/branding/
capture mode/export guard/complexity estimate, spec 88).

### Capture pipeline

`scripts/capture_video.mjs` — Playwright (sistemdeki hazır Chromium'u
kullanıyor) ile `/motion/<fixture>?capture=1` rotasına gidiyor,
`capture_ready` olana kadar bekliyor, `seek(tMs)` ile frame frame
sürüyor, her frame'i hedef çözünürlükte PNG olarak yakalıyor,
`ffmpegWrapper.mjs` ile H.264 MP4'e encode ediyor, `exports/video/`
altına video + JSON metadata (spec 60) yazıyor.

### Stable regression routes

`/motion/trust-gap` (9:16), `/motion/pattern` (9:16), `/motion/contrast`
(1:1), `/motion/dense` (16:9, `DENSE_INTELLIGENCE` preset + V7 dense
Explore fixture'ı `EXPLORE_CONTEXT` arka plan olarak).

### Tests (35 dosya / 137 test, hepsi geçti)

Spec section 77'deki 11 test TAM isimleriyle mevcut:
`test_motion_contract_validation`, `test_story_beat_to_timeline`,
`test_camera_plan`, `test_safe_zone_framing`, `test_deterministic_timeline`,
`test_format_presets`, `test_platform_presets`, `test_capture_state_machine`,
`test_layout_freeze`, `test_export_guard`, `test_video_render_job`. 24
önceki V6/V7 test dosyası hâlâ değişmeden geçiyor.

```
 Test Files  35 passed (35)
      Tests  137 passed (137)
```

`npx next build`: 16 rota, 0 TypeScript hatası (4 yeni `/motion/*` rotası
dahil).

### Gerçek MP4 export (spec section 92 — en az bir fixture)

Üç demo da gerçekten export edildi (`exports/video/`):

| Dosya | Story | Format | Süre | FPS | Çözünürlük |
|---|---|---|---|---|---|
| `pulpjuice_instagram_9x16.mp4` | Dromedairy TRUST_GAP | 9:16 | 5.0s | 15 | 1080×1920 |
| `soulfireclothing_instagram_9x16.mp4` | Soulfire PATTERN | 9:16 | 7.0s | 15 | 1080×1920 |
| `soulfireclothing_dense_16x9.mp4` | Soulfire PATTERN + V7 dense Explore arka plan | 16:9 | 8.0s | 12 | 1920×1080 |

Her biri H.264/yuv420p, gerçek `ffprobe` ile doğrulandı. Frame'ler
görsel olarak da kontrol edildi: evidence node'lar (No Refund Policy / No
Shipping Policy) beliriyor, edge'ler "Weak Trust Layer"a doğru çiziliyor,
headline ("The storefront has a trust gap.") insight-reveal sonrası
beliriyor, "Merchant Intelligence / dromedairy.us" branding sağ-alt
köşede, node'ların üstünde değil.

### Backend regression check

Bu tur `app/`, `tests/`, `main.py`, `scripts/` (backend) dosyalarına HİÇ
dokunulmadı. **238/238 passing**, V7 baseline'ıyla birebir aynı.

---

## Success criteria (spec section 97/98)

| # | Kriter | Durum |
|---|---|---|
| 1 | Story → Motion Timeline | ✅ `TimelineBuilder` |
| 2 | Story Beats → Animation | ✅ `BeatAnimator` |
| 3 | Automatic Camera Plan | ✅ `CameraPlanner` |
| 4 | 9:16/4:5/1:1/16:9 | ✅ `formats.ts`, hepsi test edildi |
| 5 | Platform Presets | ✅ X/LinkedIn/Instagram/TikTok/YouTubeShorts |
| 6 | Motion Presets | ✅ CALM/ANALYTICAL/DENSE_INTELLIGENCE |
| 7 | Explore → Story transition | ✅ `EXPLORE_CONTEXT` arka plan + dense demo |
| 8 | Story Path highlight | ✅ `EDGE_REVEAL` timeline event'leri |
| 9 | Camera movement | ✅ FIT_NODES/FOCUS_NODE/FOCUS_CLUSTER/PAN_PATH/ZOOM_OUT/FINAL_OVERVIEW |
| 10 | Headline reveal | ✅ `HEADLINE_REVEAL` event, insight sonrası |
| 11 | Branding | ✅ `BrandingOverlay`, NONE/MINIMAL/STANDARD |
| 12 | Preview | ✅ `MotionPreview` + `MotionWorkspace` |
| 13 | Scrubbing | ✅ `TimelineControls`, deterministic `seek()` |
| 14 | Capture mode | ✅ `CaptureController` + layout/interaction freeze |
| 15 | MP4 render | ✅ 3 gerçek export, `ffprobe` doğrulandı |
| 16 | Export metadata | ✅ her video yanında `.json` |
| 17 | V6/V7 bozulmadı | ✅ 24 eski test hâlâ yeşil, hiçbir V6/V7 dosyası değişmedi |

## Explicitly not built this round (spec section 83-84)

Otomatik sosyal medya paylaşımı (X/Instagram/TikTok/LinkedIn/YouTube
API'leri), TTS/AI voice/müzik üretimi, StoreRadar/StoreDoctor/Blueprint/
story ranker/semantic classifier/pattern engine değişikliği, gerçek
zamanlı 60fps capture (30fps default, 60fps opsiyonel bırakıldı ama
uygulanmadı), subtitle engine (mimari future-ready ama üretilmiyor).
