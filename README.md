# merchant-social-intelligence

A standalone Social Intelligence / Graph Storyteller Engine that turns
Merchant Intelligence data into graph relationships, store patterns, and
structured content ideas for social media.

## 1. Project objective

Given a Merchant Intelligence store profile (StoreRadar + StoreDoctor +
optional Blueprint), this project:

1. Normalizes the data into a single `NormalizedStore` model.
2. Scores data completeness and selects a small, high-integrity pilot
   dataset (default 20 stores, hard cap 50).
3. Builds a lightweight in-memory graph (NetworkX) of each store's
   attributes and signals.
4. Runs a rule-based pattern engine over that data (no ML in v1).
5. Builds an evidenced candidate pool and picks the 4-7 highest-priority
   Graph Story V2 nodes — ranked by anomaly strength, diagnostic
   importance, contrast, pattern relevance, social relevance, confidence,
   and evidence quality, never by "does this data exist" (see `## Graph
   Storyteller V2` below).
6. Links selected nodes with semantic edges (`CONTRASTS_WITH`,
   `MAY_CAUSE`, `STRENGTHENS`, ...) and computes a `story_tension` score.
7. Computes a heuristic `social_score` V2 and a `publishability`
   classification for content-prioritization.
8. Generates structured JSON + Markdown content ideas (headline, hook,
   graph story, key insight, evidence, story fingerprint), run through a
   publish-safety sanitizer before anything is written to `exports/`.

No automatic posting to any social platform happens in this version, and
no images/visuals are generated — only structured, human-readable output.

## 2. Relationship with Merchant Intelligence

This is a **completely separate, independent project**. It talks to the
Merchant Intelligence system only through its read-only HTTP API
(`app/clients/merchant_intelligence.py`). It never connects directly to
the Merchant Intelligence database, and it never issues
INSERT/UPDATE/DELETE or any other write operation. See
`app/clients/merchant_intelligence.py` — the client exposes GET-only
methods, and this is treated as a hard invariant of the project, not just
a convention.

## 3. StoreRadar / StoreDoctor / Blueprint roles

- **StoreRadar** — observable characteristics of the store: domain,
  country, category, product count, theme, apps, currency, contact
  email, linked social accounts, Meta Ads activity, Shopify/product
  verification, and other storefront metadata.
- **StoreDoctor** — store health/diagnostic signals grouped into
  `policy_trust`, `contact_conversion`, `product_page`, and
  `technical_ux` (refund/shipping/privacy policy, terms, about, FAQ,
  contact, email, live chat, viewport, sticky CTA, scripts, video,
  urgency, benefits, review app, photo reviews, rating).
- **Blueprint** — existing Blueprint analysis/recommendations, used
  as-is when available. This project **never** synthesizes Blueprint-like
  conclusions from Radar/Doctor data. When Blueprint has nothing for a
  store, the normalized model reports `{"blueprint_available": false}`
  and nothing else is inferred in its place.

## 4. Setup

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in MI_API_BASE_URL / MI_API_KEY
```

Windows (PowerShell):

```powershell
python3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # then fill in MI_API_BASE_URL / MI_API_KEY
```

If PowerShell blocks the activation script with an execution-policy error,
run once: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope
CurrentUser`. You'll know the venv is active because your prompt shows
`(.venv)` and `pip install` reports packages going into
`.venv\Lib\site-packages` rather than "already satisfied".

## 5. Environment variables

All in `.env` (see `.env.example`); never committed, never hard-coded:

| Variable | Purpose | Default |
|---|---|---|
| `MI_API_BASE_URL` | Base URL of the Merchant Intelligence read API | — (required) |
| `MI_API_KEY` | Read-only API key/token | — (required) |
| `MI_API_TIMEOUT_SECONDS` | Per-request timeout | `15` |
| `MI_API_MAX_RETRIES` | Retry attempts for transient failures (429/5xx) | `2` |
| `MI_API_CONCURRENCY` | Max concurrent API requests (hard-capped at 4 in code) | `2` |

## 6. Initial test run

Two ways to try the pipeline:

**A. Offline sample run (no API key needed)** — exercises the full
pipeline against mock fixtures and writes real files to `exports/`:

```bash
python scripts/sample_run.py
```

**B. Against the real API**, once `.env` is configured:

```bash
python main.py --limit 20
```

`--limit` controls how many stores enter the pilot dataset (default 20,
hard cap 50, per the initial pilot scope). Each run prints a structured
JSON run report (`run_id`, `stores_fetched`, `stores_eligible`,
`stores_processed`, `stores_skipped`, `graph_stories_created`, `errors`,
`duration_seconds`).

Run the test suite:

```bash
pytest -q
```

## 7. Output format

For each pilot store, two files are written to `exports/`:

- `store_<slug>.json` — sanitized `ContentOutput`:
  `store`, `social_score`, `headline`, `hook`, `primary_pattern`,
  `story_tension` (`{type, score}`), `graph_story` (`{nodes, edges}`),
  `key_insight`, `evidence` (structured `{field, value, source}` items —
  never raw metadata), `metadata` (`{node_count, edge_count}`),
  `publishability`, `recommended_format`, `story_fingerprint`.
- `store_<slug>.md` — the same content rendered as readable Markdown
  (see `app/content/markdown_renderer.py`).

Every candidate node is tagged `OBSERVED`, `DIAGNOSED`, or `INFERRED` and
carries structured evidence — see `app/insights/evidence_engine.py`.
Nothing is asserted without evidence, and `metadata` (node/edge counts) is
kept strictly separate from `evidence`.

`social_score` and `publishability` are explicitly **heuristics**, not a
validated statistical or ML model (see `app/scoring/social_score.py` and
`app/scoring/publishability.py`). Their weights/bands live in
`app/config/social_score.yaml` and `app/config/publishability.yaml` and
are hot-editable without code changes.

## Graph Storyteller V2

V2 turns the Graph Builder into a Graph Storyteller: it says what the data
*means*, not that the data exists. Concretely:

- **Never** emits a "data exists" node like "Blueprint Insight Available"
  — see `app/insights/evidence_engine.py::_trust_layer_candidate`, which
  uses Blueprint's real `insight` text (e.g. "Weak trust layer") when
  present, and produces nothing at all when Blueprint has no real content.
- **Node selection** (`app/graph/story_builder.py`) ranks every candidate
  on 7 factors (anomaly strength, diagnostic importance, contrast,
  pattern relevance, social relevance, confidence, evidence quality) and
  keeps only the top 4-7.
- **Relationships** (`app/graph/relationship_engine.py`) give edges real
  semantics (`CONTRASTS_WITH`, `MAY_CAUSE`, `STRENGTHENS`, `INDICATES`,
  `WEAKENS`, `CORRELATES_WITH`, ...) instead of a flat chain — and only
  between nodes that both have real evidence.
- **Story tension** (`app/graph/story_tension.py`) is 0 unless a real
  `CONTRASTS_WITH` edge exists; a contrast-backed story (e.g. "strong
  product page" vs. "weak trust layer") scores higher and is what makes a
  story worth publishing.
- **Key insight ranking** (`app/insights/ranker.py`) picks the single best
  candidate across the whole pool (not just the selected graph nodes) —
  and, as a documented heuristic tiebreak, favors the "gap" side of a
  contrast (a diagnosed weakness) over the "strength" side, since that's
  usually the actual story.
- **Headline/hook generation** (`app/content/headline_generator.py`,
  `app/content/hook_generator.py`) are template/deterministic — no LLM in
  this round (see Assumptions below) — and are built from the real
  headline/tension, never a report-style label like "domain.com: 4
  notable signals".
- **Duplicate-story guard**: every `ContentOutput` carries a
  `story_fingerprint` (`app/content/content_generator.py::generate_story_fingerprint`),
  a deterministic hash of primary_pattern + key_insight + top node kinds +
  tension type. No history/database dedup yet — fingerprint generation
  only, per spec.

## Graph Semantic Reasoning V3

V2 fixed "reports existence, not meaning." V3 fixes the next layer down:
correctly understanding each node's **semantic role** and the **direction**
of the relationship between nodes — not just picking the right nodes.

Two concrete bugs V3 makes structurally impossible:

- `"Clarify product promise" -> INDICATES -> "Weak Product Page"` — wrong,
  because a *recommendation* is not a *diagnosis*. Correct:
  `"Weak Product Page" -> REQUIRES_ACTION -> "Clarify Product Promise"`.
- `"Clarify product promise" -> INDICATES -> "Strong Product Page"` — wrong
  for the same reason, and also because "Strong Product Page" must be
  backed by its own evidence (e.g. `"8 Gallery Images" -> SUPPORTS ->
  "Strong Product Page"`), never "indicated" by an unrelated recommendation.

How it works:

- **`SemanticType`** (`app/schemas/insight.py`) replaces the old
  OBSERVED/DIAGNOSED-only tagging with 12 finer-grained roles: OBSERVED,
  DIAGNOSIS, INFERENCE, RECOMMENDATION, RISK, OPPORTUNITY, STRENGTH,
  WEAKNESS, PATTERN, CATEGORY, CONTEXT, UNKNOWN. Every candidate/node gets
  exactly one.
- **`app/insights/blueprint_classifier.py`** classifies raw Blueprint text
  into DIAGNOSIS/RECOMMENDATION/RISK/OPPORTUNITY/PATTERN/UNKNOWN
  *before* it becomes a candidate — deterministic, rule-based (imperative
  verb detection, keyword rules), no LLM. This is what stops "Clarify
  product promise" from ever being treated as a diagnosis.
- **`app/insights/storedoctor_classifier.py`** classifies aggregated
  StoreDoctor signal ratios into STRENGTH/WEAKNESS (a single raw signal
  stays OBSERVED — it only becomes a diagnosis once aggregated).
- **`app/graph/edge_compatibility.py`** is a closed-world allow-list of
  valid `(source_semantic_type, relation, target_semantic_type)` triples.
  Anything not listed is invalid by default — this is what makes
  `RECOMMENDATION -> INDICATES -> STRENGTH/WEAKNESS` structurally
  impossible rather than merely "not currently generated."
- **`app/graph/edge_validator.py`** checks every candidate edge (types,
  direction, evidence on both sides) against that matrix before it can
  enter a Graph Story. Rejected attempts are recorded with a reason in a
  structured trace used for `graph_quality_score` — never exposed in
  public output.
- **`app/graph/relationship_engine.py`** is now the *only* place edges are
  created. The old V2 flat `(kind_a, kind_b) -> relation` lookup table —
  including its unguarded "any `pattern:`-prefixed kind -> INDICATES ->
  anything" fallback — is gone. That fallback was the root cause of the
  reported bug class.
- **`app/graph/contrast_engine.py`** detects STRENGTH-vs-WEAKNESS-style
  contrasts across the full candidate pool (not just selected nodes), only
  when both sides carry real, distinct evidence.
- **`app/insights/contradiction_detector.py`** never silently resolves
  disagreement between sources (e.g. Doctor says "Strong Product Page",
  Blueprint implies weak messaging on the same dimension) — every
  contradiction is reported (`contradiction_detected` + reason), and only
  the higher-confidence/better-evidenced side is used for story
  construction.
- **Story State** (`app/graph/story_state.py`) gates whether a headline,
  hook, or key_insight may even be produced: NO_DATA, INSUFFICIENT_DATA,
  OBSERVATION_ONLY, DIAGNOSIS_FOUND, RELATIONSHIP_FOUND, STORY_FOUND —
  `PUBLISHABLE`/`HIGH_PRIORITY` are represented separately via the
  existing `publishability` field. A store with only "72 Products" /
  "apparel" and nothing else diagnosable comes out `OBSERVATION_ONLY` with
  `headline=null`, `hook=null`, `key_insight=null`,
  `publishability=SKIP` — see `bingeknitting.mx` in
  `scripts/sample_run.py`.
- **Observation != Insight, Recommendation != Diagnosis** (spec sections
  12-13): `ContentOutput` now has separate `observations` (list of plain
  facts), `key_insight` (nullable, only ever drawn from
  DIAGNOSIS/STRENGTH/WEAKNESS/RISK/OPPORTUNITY/PATTERN/INFERENCE), and
  `recommendations` (their own field, never eligible to be the
  key_insight).
- **`graph_quality_score`** (`app/scoring/graph_quality.py`, 0-100) is a
  new score distinct from `social_score`: it measures how *trustworthy*
  the constructed graph is (valid-edge ratio, semantic consistency,
  evidence coverage, orphan-node ratio) and applies a real penalty for
  detected contradictions and any node that (shouldn't, but might) lack
  evidence.
- **Social score V3** (`app/scoring/social_score.py`,
  `app/config/social_score.yaml`) adds `semantic_edge_quality`,
  `key_insight_strength`, and `contrast_strength` as explicit components
  alongside the V2 signals — config-editable weights, still a documented
  heuristic, not a statistical model.

Full pipeline order:

```
RAW DATA -> NORMALIZED DATA -> SEMANTIC CLASSIFICATION -> EVIDENCE LINKING
  -> VALID EDGE GENERATION -> CONTRAST DETECTION -> KEY INSIGHT RANKING
  -> STORY CONSTRUCTION -> SOCIAL SCORING
```

Regression fixtures (`tests/fixtures/sample_bundles.py`,
exercised in `scripts/sample_run.py` and the 13 new `tests/test_*.py`
files covering this round): `acmebabyco.com` (a weak, evidenced product
page correctly REQUIRES_ACTION a recommendation), `cgawatches.com` (a
strong, evidenced product page with an unrelated recommendation kept
completely out of the graph), and `bingeknitting.mx` (an
observation-only store with no fabricated headline/hook/insight).

## Graph Story Intelligence V4

V3 correctly picked the *first correct* story. V4's mandate: "the graph must
no longer select the first correct story, but the most valuable and most
differentiated story among the available data." Four problems V4 fixes:
different stores repeating the same story shape, low-information evidence
(`product_title exists`) outranking strong diagnostic evidence just by
dict-order, graphs that are technically correct but socially mundane, and
`RELATIONSHIP_FOUND`-level output prematurely generating a headline/hook.

**Evidence Ranking** (`app/insights/evidence_ranker.py`) scores every raw
evidence fact 0-100 from 7 weighted components (diagnostic_power,
specificity, rarity, contrast_value, social_readability, confidence,
non_redundancy) — `gallery_image_count=8` now reliably outscores
`product_title=True`, regardless of which one happened to appear first in a
signal dict. **Semantic Evidence Clusters**
(`app/insights/semantic_clusters.py`) group raw field names by what they're
about (MESSAGE_CLARITY, PRODUCT_MEDIA, TRUST, SOCIAL_PROOF, CONVERSION,
CATALOG, TECH_STACK) so `rank_and_suppress()` can cap redundant same-cluster
evidence at 1-2 facts per diagnostic candidate.

**Story Candidate Generation** (`app/graph/story_candidates.py`) is the
architectural change: the pipeline no longer builds one ranked node list
directly into the final graph. It generates several independent
`StoryCandidateGraph` objects per store — a plain evidence-support candidate
per top-ranked anchor, a pattern-derived/multi-evidence-compression
candidate, one contrast candidate per detected contrast, and a catalog-
anomaly candidate when `product_count`'s `anomaly_strength >= 0.7` — and
`app/graph/story_selector.py` scores every one of them
(`app/scoring/story_candidate_score.py`: semantic_quality 0.20,
evidence_strength 0.20, contrast_strength 0.15, novelty 0.15,
pattern_strength 0.10, social_readability 0.10, visual_graph_quality 0.10,
config-driven) and picks the single best.

**Multi-Evidence Compression**: several evidence facts backing the same
underlying claim (e.g. `gallery_image_count`, `has_product_gif`,
`has_product_page_faq`, `benefit_count` — all PRODUCT_MEDIA) compress into
one `SemanticType.DERIVED` node ("Rich Product Content") with the raw facts
preserved in `derived_from`. NO EVIDENCE -> NO DERIVED NODE still holds —
`app/graph/story_candidates.py::_build_derived_node` returns `None` when
there's nothing to compress.

**Pattern Discovery V2** (`app/scoring/pattern_discovery.py`) is distinct
from V1-V3's single-boolean-rule `pattern_engine.py` (kept, still feeds the
physical STORE graph): every rule here requires a real multi-signal,
cluster-level combination (e.g. `MEDIA_RICH_PRODUCT_PAGE` needs 3+ present
PRODUCT_MEDIA signals) and every match carries `{pattern_id, confidence,
supporting_evidence, semantic_clusters}` — never a bare boolean.

**Novelty Engine** (`app/graph/novelty_engine.py`) — a lightweight local
JSON history file (`data/story_history.json`, capped at 500 entries; never a
new database) drives `cross_store_novelty`, `intra_store_novelty`,
`duplicate_story_penalty` (-30 exact / -20 high-similarity / -10 moderate,
config-driven), and `archetype_diversity_penalty` (penalizes an archetype
that dominated the last N published stories).

**Story Fingerprint V2** (`app/content/content_generator.py::generate_story_fingerprint_v2`)
hashes the full semantic shape — node semantic types, edge relations, key
insight type, evidence clusters, pattern id, contrast type, recommendation
type, story structure — not just `primary_pattern + node kinds`, so
`STRENGTH+SUPPORTS+PRODUCT_MEDIA` and `STRENGTH+SUPPORTS+MESSAGE_CLARITY`
fingerprint differently even though they share a node/edge shape.

**Headline/Hook Gate** (spec section 20): `NO_DATA` through
`RELATIONSHIP_FOUND` now all default to `headline=null, hook=null` — V3 let
`RELATIONSHIP_FOUND` through; V4 tightens this so a low-information
RELATIONSHIP_FOUND story (e.g. only `product_title`/`product_headline`
exist) never fabricates a headline like `"Strong product page."`.

**Publishability V2** (`app/scoring/publishability.py::classify_publishability_v2`)
is no longer social-score-only: it requires `story_state >= STORY_FOUND`,
`graph_quality_score`, `evidence_strength`, `story_candidate_score`, and
`novelty_score` to each individually clear a configured threshold, and
`unsupported_claims == 0`. Every classification returns a machine-readable
`publishability_reason` slug (`low_story_novelty`, `insufficient_evidence`,
`observation_only`, `low_graph_quality`, `duplicate_story`,
`no_meaningful_contrast`, `low_social_value`,
`high_evidence_and_story_value`) — never a bare `"SKIP"`.

**Graph Quality V2** (`app/scoring/graph_quality.py`) adds `redundancy`
(penalizes duplicated semantic-evidence-clusters within one story) and
`compactness` (ideal Graph Story size ~3 nodes) components. **Orphan Node
Handling / Category & Product Count Context Rules** (spec sections 24-26):
`product_count` and `category` are excluded from `_ANCHOR_TYPES` in
`app/graph/story_candidates.py`, so they never become the anchor of a story
purely because they exist — `product_count` can only re-enter the graph via
the catalog-anomaly candidate when genuinely anomalous; otherwise both stay
in `ContentOutput.observations`.

Full V4 pipeline order:

```
RAW -> NORMALIZED -> SEMANTIC CLASSIFICATION -> EVIDENCE LINKING
  -> VALID EDGE GENERATION -> CONTRAST DETECTION -> PATTERN DISCOVERY
  -> STORY CANDIDATE GENERATION -> NOVELTY / DUPLICATE / DIVERSITY SCORING
  -> BEST STORY SELECTION -> STORY STATE -> GRAPH QUALITY -> SOCIAL SCORING
  -> PUBLISHABILITY V2 -> CONTENT GENERATION -> SANITIZE
```

Regression fixtures added this round: `bettymaewrote.com` (low-information
evidence stays `RELATIONSHIP_FOUND`/`SKIP` with no fabricated headline),
`cgawatches.com` (the ranking engine now prefers real diagnostic evidence —
gallery/gif/FAQ/benefits, compressed into a "Rich Product Content" DERIVED
node — over generic "exists" fields), `storefrontnorth.ca`, `luxeboutique.uk`,
`quickcart.au`, `cozycandles.de`. 16 new `tests/test_*.py` files cover
evidence ranking, redundancy suppression, candidate generation/ranking,
duplicate/diversity penalties, fingerprint V2, pattern discovery/confidence,
multi-evidence compression, orphan-node/category/product-count exclusion,
the headline/hook gate, and publishability reasons — see
`V4_DIVERSITY_REPORT.md` and `V4_OLD_VS_NEW_COMPARISON.md` for the full
cross-store report and worked before/after examples.

Explicitly out of scope this round (per spec): LLM integration, Neo4j / any
graph database migration, frontend, Canva, social API, scheduler,
auto-publish, Meta Ads integration, new data collection, image generation.

## Graph V5 — Story Polish + Renderer-Ready Output

V4 picked the best story; V5's job is turning that story into a complete,
consistent, visualizable data contract for a future Interactive
Intelligence Graph Renderer — no frontend, canvas, or animation is built
this round, only the JSON shape it will eventually consume.

**Canonical graph direction fix**: `app/content/markdown_renderer.py` was
silently inverting edge direction — it zipped the NODE LIST in order and
matched edges by an unordered `{a, b}` set, so `edge['relation']` could
print between the wrong pair in the wrong order. It now reads
`graph_story.edges` directly and groups multiple sources into one target
(`A ─┐ / B ─┘ / ├── SUPPORTS ──→ C`) instead of ever fabricating a linear
chain from node-list order.

**Story-Pattern Alignment** (`app/scoring/pattern_alignment.py`):
`story_pattern_alignment_score` (0-100) measures how related a discovered
pattern actually is to the winning story (shared evidence clusters, shared
evidence facts, whether the pattern is literally what produced the
winner). **Primary Pattern Selection V2**: `primary_pattern` is no longer
just the highest-confidence discovered pattern — `select_primary_pattern()`
re-ranks every discovered pattern by `pattern_selection_score` (confidence
+ alignment + evidence_overlap + semantic_relevance + social_value,
normalized) and only promotes one if it clears a minimum relevance bar.
Below that bar, `primary_pattern` is `null` — explicitly preferred over
forcing an unrelated pattern onto the story. Every pattern not selected as
primary is kept in `secondary_patterns`, never silently dropped.

**Archetype-Aware Copy Engine** (`app/content/archetype_copy.py`): replaces
the old one-size-fits-all headline/hook generator with 11 archetype-specific
copy families (PATTERN, TRUST_GAP, CONVERSION_GAP, PRODUCT_EXPERIENCE,
STRENGTH_PROOF, WEAKNESS_DIAGNOSIS, CONTRAST, ANOMALY, RISK, OPPORTUNITY,
TECH_STACK), each built only from real data already on the winning story
(key_insight, primary_pattern, top evidence facts, tension) — never a new,
uninvestigated claim. Template choice within a family is deterministic
(hashed off the story's own fingerprint), so re-running the same story
produces the same copy. A runtime guard stops positive-archetype stories
(PATTERN, STRENGTH_PROOF, OPPORTUNITY, PRODUCT_EXPERIENCE) from ever
falling back to the old generic negative filler line ("The data points to
a specific, fixable gap...").

**Publishability Reason V2** (`app/scoring/publishability.py`): the old
lowercase slugs (`"high_evidence_and_story_value"`) are replaced by a fixed
`PUBLISHABILITY_REASON_CODES` enum (`OBSERVATION_ONLY`,
`INSUFFICIENT_EVIDENCE`, `LOW_STORY_VALUE`, `LOW_GRAPH_QUALITY`,
`LOW_NOVELTY`, `DUPLICATE_STORY`, `NO_PATTERN_OR_CONTRAST`,
`STRONG_STORY_LOW_SOCIAL_SCORE`, `PUBLISHABLE_STORY`, `HIGH_PRIORITY_STORY`,
`UNSUPPORTED_CLAIM`, `SEMANTIC_CONFLICT`) plus
`describe_publishability_reason()` returning the full `{code, summary,
factors}` object — public output keeps only `{code, summary}`, `factors`
(raw numeric scores) stays internal/debug.

**Renderer-Ready Node/Edge Schema** (`app/graph/renderer_metadata.py`,
`app/schemas/insight.py`): every `StoryNode` now carries a `render` block
(`group`, `importance` 0-100, `depth`, `compact_label`, `value_label`,
`emphasis`) and every `StoryEdge` a deterministic `id` + `render` block
(`importance`, `animated`, `emphasis`) — purely presentational metadata,
never a substitute for `semantic_type`, and never an x/y coordinate or a
hard-coded color (colors/layout stay a frontend concern). `story_path`
(the narration order), `story_beats` (EVIDENCE_REVEAL /
PATTERN_FORMATION / CONTRAST_REVEAL / INSIGHT_REVEAL /
RECOMMENDATION_REVEAL / ...), `clusters` (only real shared
semantic-evidence-clusters, never fabricated), and `layout_hint`
(`layered`/`radial`/`clustered` mode, never a coordinate) round out
`GraphStory`. A complexity guard (`MAX_VISIBLE_NODES=7`,
`MAX_VISIBLE_EDGES=8`) keeps the STORY view compact even if more raw
evidence exists underneath.

**Null vs. Zero Evidence** (spec sections 35-36): `_signal_present()`
(`app/utils/normalization.py`) now returns `None` for a signal we never
measured — distinct from a real, measured `False`/`0` — so
`review_count=null` can never be treated as `review_count=0` and silently
become negative evidence for a WEAKNESS claim. **Duplicate Evidence
Cleanup**: the public evidence list's dedup key is now
`source+field+normalized_value+supports`, so the same fact backing the
same node can never appear twice. **Grammar/Label Polish**
(`app/insights/label_grammar.py`): fixes the "No Refund Policys" /
"No Shipping Policys" bug — count fields pluralize with correct English
grammar ("Policy" -> "Policies"), boolean fields stay singular ("No Refund
Policy").

**Social Story Renderer Contract** (`app/content/renderer_contract.py`):
`build_renderer_contract()` assembles the versioned section-29 JSON shape
(`renderer_contract_version`, `view_mode`, `graph_story` with
`story_path`/`story_beats`/`clusters`/`layout_hint`, `scores` including
`story_pattern_alignment`, structured `publishability`) directly from the
already-sanitized public dict — `RENDERER_CONTRACT_VERSION = "1.0"`
(`app/schemas/insight.py`) lets a future frontend manage backward
compatibility against it.

Regression fixtures added this round: `soulfireclothing.com` (spec section
31 — a real content-rich product page whose headline must reflect the
actual MEDIA_RICH_PRODUCT_PAGE pattern, not the old generic "Strong product
page.") and `dromedairy.us` (spec section 32 — a trust-anchored story where
a real but semantically-unrelated WEAK_MESSAGE_LOW_MEDIA pattern is
discovered but correctly never promoted to `primary_pattern`). 16 new
`tests/test_*.py` files cover edge-direction preservation, story-pattern
alignment, primary-pattern selection, both new archetype copy families, the
positive-archetype negative-hook guard, publishability reason V2, node/edge
render metadata, story_path, story_beats, visual clusters, layout hints,
the renderer contract version, duplicate-evidence cleanup, null-vs-negative
evidence, and label pluralization — see `V5_STORY_POLISH_REPORT.md` for the
full pre-implementation findings, regression risk assessment, and final
5-store (plus 2 new fixtures) comparison table.

Explicitly out of scope this round (per spec): React, Next.js, React Flow,
Cytoscape, Sigma.js, GSAP, Framer Motion, any frontend, image/video
generation, social posting, Neo4j, any graph database, LLM integration,
Meta Ads integration.

## Graph V6 — Interactive Intelligence Graph Renderer

The first real visual layer, built on top of V5's renderer contract
without changing it. Lives entirely in a new, separate `renderer/`
package (Next.js 14 + React 18 + TypeScript + React Flow 11 + Zod +
Tailwind + Framer Motion) — nothing in `app/`, `tests/`, `main.py`, or
`scripts/` was touched.

The renderer reads `nodes`, `edges`, `story_path`, `story_beats`,
`clusters`, `layout_hint`, render importance/depth/group, story
archetype, headline, and hook straight from the V5 contract and infers
nothing itself: edge direction, semantic grouping, node importance,
depth, and story ordering are all backend-computed and copied verbatim.
A Zod schema validates every contract at the boundary and reports a
distinct "unsupported version" state versus a shape error.

Highlights: a dark, low-noise "intelligence canvas" with compact data-card
nodes (one thin component per `render.group`: EVIDENCE / STRENGTH /
WEAKNESS / PATTERN / RISK / OPPORTUNITY / RECOMMENDATION / CONTEXT /
OBSERVATION / STORE, all built on one shared card shell); a highlighted,
animated story-path edge distinct from the rest of the graph; three
deterministic layout engines (layered/LR as the V6 default, radial,
clustered) dispatched by `layout_hint.mode`; story-beat-driven reveal
playback (Play/Pause/Restart/Next/Previous) with `prefers-reduced-motion`
support; zoom/pan/fitView plus a "Fit Story" control; node click for a
debug detail panel and hover for connected-neighborhood emphasis; a
collapsed-by-default legend and score/debug drawer; and a social-capture
preview frame (16:9 / 1:1 / 4:5 / 9:16) with no export pipeline yet.

Five renderer-contract fixtures were generated directly from the real
Python pipeline (isolated per-store history, not hand-authored) covering
TRUST_GAP, PATTERN, CONTRAST, STRENGTH_PROOF, and OBSERVATION_ONLY, used
both for the dev-only fixture switcher and as frontend regression
fixtures at stable routes (`/trust-gap`, `/pattern`, `/contrast`,
`/strength`). `renderer/tests/` (Vitest) covers contract validation,
unsupported-version handling, the adapter, edge direction, story-path
highlighting, story-beat order, layout depth mapping, node importance
mapping, cluster mapping, and the empty-graph state — 30 tests, all
passing; `npm run build` passes a full production build and TypeScript
typecheck with zero errors. See `V6_INTERACTIVE_GRAPH_REPORT.md` and
`renderer/README.md` for the full pre-implementation findings and
architecture notes.

Explicitly out of scope this round (per spec): PNG/MP4/GIF export or
screenshot automation, social publishing, Canva, image/video generation,
Neo4j, LLM integration, Meta Ads, a new crawler, or any backend
semantic/recommendation logic change.

## Graph V7 — Explore Mode + High-Density Intelligence Network

A second view mode alongside V6's STORY mode, added entirely as new files
inside `renderer/` — V6's renderer contract, adapter, node/edge system,
story playback, layout engines, and design tokens were not rewritten.
`StoryGraph` and `app/page.tsx` gained small, additive changes (a
`forwardRef` renderer handle and a `captureMode` prop); everything else
V7 needed lives in new modules.

A `StrictViewMode = "STORY" | "EXPLORE"` toggle (with `1`/`2` keyboard
shortcuts) switches between V6's existing story canvas and a new
high-density Explore canvas driven by a separate, additive **Explore
Contract v1.1** (`lib/contract/exploreTypes.ts`/`exploreSchema.ts`) —
its own scope/nodes/edges/clusters/metrics/layout-hint shape, validated
independently from the V6 STORY contract so a failure on one path can
never be misreported through the other. No real Explore backend endpoint
exists yet; V7 runs entirely on generated fixtures.

Both `StoryGraph` (V6) and the new `ExploreGraph` implement the same
`GraphRendererHandle` interface (`fit`/`fitToNodes`/`focusNode`/
`focusCluster`/`destroy?`, via `forwardRef`/`useImperativeHandle`) —
a renderer abstraction that didn't exist before this round, added so the
contract isn't tied to a specific rendering technology. React Flow's
performance was measured directly (production build, 200 nodes/500
edges: ~1.46s initial load, ~720ms pan, ~230ms zoom) before deciding to
stay on React Flow rather than migrate to Sigma.js/WebGL, per the spec's
"measure first" instruction.

Highlights: cluster-first rendering with 12 taxonomy keys and collapsible
cluster regions (collapse produces one `visual_only=true` aggregate node,
never fed into story/semantic logic, and is fully reversible — the
original node/edge arrays are never mutated); 4-level semantic zoom
(overview/cluster/node/detail) to avoid render storms while panning;
edge density filtering (ALL/IMPORTANT-default/STORY_RELEVANT) and a
node importance filter (all/top25/top10/critical) that are both pure
visibility filters — data is never deleted; semantic-type and dev-only
source filters; search-by-label/domain/pattern with focus + 1/2/3-hop
neighborhood emphasis (default 1-hop); a path finder between two selected
nodes (directed BFS with an undirected fallback) that only highlights
existing contract edges, never asserts a new relationship; a "Show Story
Path" overlay that dims the dense network and reuses V6's exact
beat-reveal algorithm (extracted into `lib/story/reveal.ts` so both modes
share one implementation) so V6's playback controls work inside the
dense Explore canvas too; a deterministic (no `Math.random()`) clustered
layout using a phyllotaxis/sunflower packing per cluster; a Node Detail
Drawer V2 with frontend-computed degree/in-degree/out-degree explicitly
labeled "visual graph metric," never presented as a Merchant Intelligence
finding; a `captureMode` state (hides dev controls/toolbar/selection
borders, keeps branding/headline) preparing for future export tooling;
and graphs over 1000 nodes get a "performance may be reduced" warning
rather than being silently truncated.

Three fixtures back the demo: a single-merchant Explore graph
(soulfireclothing.com, 42 nodes/100 edges across 9 clusters), a
cross-store Category Explore graph (10 real merchant domains sharing 3
patterns, 103 nodes/260 edges/11 clusters), and a synthetic high-density
performance fixture clearly labeled `(DEMO_ONLY)` on every node and
`source: "fixture:dense_demo"` (200 nodes/500 edges/14 clusters) — never
mixed with production-shaped data. Stable regression routes:
`/explore/merchant`, `/explore/category`, `/explore/dense`,
`/explore/story-overlay`.

`renderer/tests/` gained 15 new files (92 tests total across 24 files,
all passing) covering contract validation, view-mode switching, cluster
collapse/expand, semantic zoom, node/edge filtering, search+focus,
neighborhood, path finding, story overlay, story playback inside
Explore, the renderer abstraction, the high-density fixture, and capture
mode. `npm run build` passes cleanly (12 routes, 0 TypeScript errors).
See `V7_EXPLORE_MODE_REPORT.md` for the full pre-implementation findings,
performance measurements, and architecture notes.

Explicitly out of scope this round (per spec): social publishing APIs,
autonomous publishing, Meta Ads scraping changes, StoreRadar/StoreDoctor/
Blueprint rewrites, LLM integration, Neo4j migration, recommendation
logic changes, image/video generation, and a real Explore backend
endpoint (V7 is fixture-driven).

## Graph V8 — Motion Capture + Social Video Engine

Turns a selected, EXISTING intelligence story into a short social video —
automatic camera movement, beat-driven reveal animation, and format-aware
scene composition — without regenerating or inventing any claim. Added
entirely as new modules (`renderer/lib/motion/`, `renderer/components/
motion/`, `renderer/app/motion/*`, `renderer/scripts/capture_video.mjs`);
none of V6's STORY mode or V7's EXPLORE mode files were touched.

The core rule carried through every module: **NO BACKEND STORY -> NO
GENERATED SOCIAL STORY**. A new, fully separate **Motion Contract v1.0**
(`lib/motion/MotionContract.ts`/`motionSchema.ts`, validated
independently from the STORY/EXPLORE contracts) re-expresses an existing
renderer contract's `story_beats`/`story_path` as a motion composition —
camera plan, timeline, background/branding/capture config — and never
adds a node, edge, pattern, or recommendation the backend didn't already
produce.

`MotionEngine.buildMotionContract()` is the single entry point: it
deterministically builds a duration (beat-count heuristic, 20s max,
configurable), a `TimelineBuilder`-generated timeline (story beats mapped
to motion event types like `EVIDENCE_REVEAL`/`PATTERN_FORMATION`/
`INSIGHT_REVEAL`), and a `CameraPlanner`-generated camera plan (calm,
story-following moves — `FIT_NODES`/`FOCUS_NODE`/`FOCUS_CLUSTER`/
`PAN_PATH`/`ZOOM_OUT`/`FINAL_OVERVIEW` — framed against the SAME
deterministic layout coordinates the renderer itself uses, respecting
per-format safe zones so overlays never cover story nodes). All four
social formats are supported (9:16 default, 4:5, 1:1, 16:9) with logical
target resolutions (1080×1920 down to 1920×1080); 5 platform presets (X,
LinkedIn, Instagram, TikTok, YouTube Shorts) set presentation-only
defaults (format/caption placement/motion preset/branding) and never
change which nodes or claims appear; 3 motion presets (CALM/ANALYTICAL-
default/DENSE_INTELLIGENCE) tune pacing and background density.

A lightweight SVG-based `MotionPreview` component (deliberately not React
Flow, so camera motion stays fully deterministic for capture) renders the
scene, with a beat-driven node/edge reveal (`BeatAnimator`), a scene state
machine (`IDLE/PREPARING/INTRO/PLAYING/HOLD/OUTRO/COMPLETE`), background
modes (`STORY_ONLY`/`LOCAL_NEIGHBORHOOD`-default/`EXPLORE_CONTEXT` — the
last one dims the actual V7 dense Explore fixture behind the story rather
than fabricating extra nodes, with a logged, non-silent fallback to
`LOCAL_NEIGHBORHOOD` if the Explore context is too large), a headline/hook
caption layer with a text-density guard, and a branding overlay that
respects the same SHOW/ANONYMIZE/HIDE_DOMAIN config Explore mode uses.
`TimelineControls` adds Play/Pause/Restart/Scrub/Next-Beat/Previous-Beat
plus a dev-only playback-speed control and a read-only Motion Contract
Debugger drawer. Capture mode V2 (`CaptureController`) adds a real
readiness gate (fonts/layout/motion all initialized before capture
starts), a layout freeze (node positions snapshot once and never
recompute mid-capture), and an interaction freeze (pan/zoom/hover/
selection disabled — the camera is driven only by the motion engine).

Real video capture is implemented via Playwright deterministic frame
capture + ffmpeg encode (chosen over MediaRecorder specifically for
reproducibility: the same story + same preset always produces the same
video, since each frame is captured by explicitly seeking the timeline
rather than depending on real-time animation). `scripts/capture_video.mjs`
drives a `/motion/<fixture>?capture=1` route, waits for capture-readiness,
seeks frame-by-frame, screenshots each frame at the exact target
resolution (no upscaling — the canvas is vector/SVG-based), and encodes
to H.264 MP4 via a small, injection-safe ffmpeg wrapper
(`lib/motion/ffmpegWrapper.mjs`) with temp-directory cleanup scoped to the
OS temp root. A `VideoRenderJob` state machine (`QUEUED -> PREPARING ->
CAPTURING -> ENCODING -> COMPLETED/FAILED`, with cancellation) models one
capture attempt — no queue infrastructure, per spec.

Three real demo videos were exported to `exports/video/` (kept separate
from the raw intelligence data exports) with JSON metadata alongside each:
a Dromedairy TRUST_GAP story (9:16, 5s), a Soulfire PATTERN story (9:16,
7s), and a Soulfire PATTERN story with the V7 200-node dense Explore
fixture dimmed in the background (16:9, 8s, `DENSE_INTELLIGENCE` preset).
All three were verified with `ffprobe` (H.264, correct target resolution)
and visually spot-checked frame by frame.

An export guard (`exportGuard`) gates video export on the backend's OWN
`publishability` label — `PUBLISHABLE`/`HIGH_PRIORITY` export by default,
`LOW_PRIORITY` needs an override, anything else (including `SKIP`) needs
an explicit dev override — without recomputing or overriding that
publishability judgement itself. A render-complexity estimator
(node/edge count, duration, resolution, fps -> LOW/MEDIUM/HIGH) is
explicitly a performance signal, not an intelligence claim.

`renderer/tests/` gained 11 new files matching spec section 77's exact
required names (contract validation, story-beat-to-timeline mapping,
camera plan, safe-zone framing, deterministic timeline, format presets,
platform presets, capture state machine, layout freeze, export guard,
video render job) — 137 tests across 35 files total, all passing, with
zero changes to the 24 pre-existing V6/V7 test files. `npm run build`
passes cleanly (16 routes including 4 new `/motion/*` regression routes,
0 TypeScript errors). See `V8_MOTION_VIDEO_REPORT.md` for the full
pre-implementation findings, capture-strategy rationale, and architecture
notes.

Explicitly out of scope this round (per spec): automatic posting to any
social platform's API, AI voice/TTS/music generation, and any change to
StoreRadar/StoreDoctor/Blueprint/the story ranker/the pattern engine —
this round only composes an EXISTING story into motion, it never
generates one.

## 8. Security limits

- **Read-only, always.** The Merchant Intelligence client only exposes
  GET methods. There is no code path that can write to the Merchant
  Intelligence system.
- **No direct DB access.** All data comes through the documented API.
- **No API key logging.** The client redacts `Authorization` before any
  log line (`app/clients/merchant_intelligence.py::_redact_headers`).
- **`.env` is git-ignored** and the API key is never hard-coded.
- **Publish sanitizer.** `app/content/publish_sanitizer.py` is the single
  choke point between analysis and `exports/`. It strips internal IDs,
  crawler/worker metadata, API/auth information, internal
  confidence/debug fields, and redacts email addresses before anything is
  written or exported. `app/content/exporter.py` only accepts already
  sanitized dicts — it has no code path that accepts raw pipeline
  objects, so it's structurally hard to leak internal fields.
- **No automatic social posting** in this version — output is structured
  files only.

## Architecture

```text
merchant-social-intelligence/
├── app/
│   ├── api/               # store fetch/selection orchestration
│   ├── clients/            # read-only Merchant Intelligence HTTP client
│   ├── graph/
│   │   ├── builder.py            # physical STORE graph (NetworkX, schema-validated edges)
│   │   ├── story_builder.py      # V2 node selection (7-factor priority ranking)
│   │   ├── relationship_engine.py# semantic edges (CONTRASTS_WITH, MAY_CAUSE, ...)
│   │   └── story_tension.py      # 0-100 contrast/tension score
│   ├── insights/
│   │   ├── insight_engine.py     # OBSERVED/DIAGNOSED/INFERRED insights (feeds RISK nodes)
│   │   ├── evidence_engine.py    # StoryCandidate pool + structured evidence
│   │   └── ranker.py             # key_insight_ranker
│   ├── scoring/
│   │   ├── pattern_engine.py     # rule-based pattern detection
│   │   ├── social_score.py       # heuristic social_score V2
│   │   └── publishability.py     # social_score -> SKIP/LOW_PRIORITY/PUBLISHABLE/HIGH_PRIORITY
│   ├── content/
│   │   ├── headline_generator.py # template-based, no LLM
│   │   ├── hook_generator.py     # template-based, no LLM
│   │   ├── content_generator.py  # orchestrates + story_fingerprint
│   │   ├── markdown_renderer.py  # V2 Markdown export
│   │   ├── publish_sanitizer.py  # single choke point before exports/
│   │   └── exporter.py           # writes JSON + Markdown
│   ├── schemas/            # Pydantic models (raw + normalized + insight/story + graph)
│   ├── utils/              # normalization, pilot selection, logging
│   └── config/              # settings, social_score.yaml, patterns.yaml, publishability.yaml
├── templates/                # platform-specific content templates (instagram/linkedin/x)
├── exports/                  # sanitized JSON + Markdown output (git-ignored in real runs)
├── tests/                    # pytest suite + mock fixtures (no live API calls)
├── scripts/
│   └── sample_run.py         # offline end-to-end demo, no API key required
├── main.py                    # CLI entrypoint (`python main.py --limit 20`)
├── .env.example
└── requirements.txt
```

## Assumptions made in this delivery

Since no live Merchant Intelligence API schema/spec was provided, the
following were assumed and are isolated to a small surface area so they're
easy to correct later:

- **API shape**: `GET /v1/stores`, `GET /v1/stores/{id}/radar`,
  `GET /v1/stores/{id}/doctor`, `GET /v1/stores/{id}/blueprint`, all in
  `app/clients/merchant_intelligence.py`. Update these paths/response
  parsing once the real API contract is available.
- **StoreDoctor raw payload shape**: assumed to be grouped as
  `policy_trust` / `contact_conversion` / `product_page` /
  `technical_ux` dicts of `{signal_name: value}` (see
  `app/schemas/raw.py::RawStoreDoctor` and
  `app/utils/normalization.py::DOCTOR_SIGNAL_GROUPS`).
- **Blueprint's real diagnostic text** is assumed to arrive as a single
  `insight: str` field on the raw Blueprint payload (e.g. `"Weak trust
  layer"`) — see `app/schemas/raw.py::RawBlueprint.insight`. Adjust this
  if the real API exposes Blueprint's diagnosis differently (e.g. nested
  inside `recommendations`).
- **Data completeness scoring weights** (radar 50% / doctor 35% /
  blueprint 15%) and the **70/100 pilot eligibility threshold** are
  starting heuristics — see `app/utils/normalization.py` and
  `app/utils/pilot_selection.py`. Tune once real data distributions are
  known.
- **Pattern thresholds** in `app/config/patterns.yaml` are illustrative
  starting points, not derived from real data yet.
- **Node-selection priority weights** (`app/graph/story_builder.py::NODE_PRIORITY_WEIGHTS`)
  and **key-insight ranking weights** (`app/insights/ranker.py::KEY_INSIGHT_WEIGHTS`,
  including the "gap beats strength" tiebreak bonus) are hard-coded
  constants, not YAML-config-driven like `social_score`/`publishability`/
  `patterns` — a deliberate scope cut to keep this round's diff focused.
  Move them to config the same way if they need frequent tuning.
- **Relationship + tension type coverage** (`app/graph/relationship_engine.py::_RELATION_RULES`,
  `app/graph/story_tension.py::_TENSION_TYPE_BY_KIND_PAIR`) covers the
  candidate kinds this round's evidence engine actually produces (trust
  layer, product page, photo reviews, ad activity, product count,
  pattern-derived candidates, conversion friction). Unknown kind pairs
  simply produce no edge/tension — extend these tables as new candidate
  kinds are added to `evidence_engine.py`, don't force a match.
- **`templates/instagram|linkedin|x`** are currently empty placeholders
  for future platform-specific formatting of `ContentOutput` — not
  built out in this phase (see `recommended_format` on `ContentOutput`
  for the forward-compatible hook).
- Per spec: no LLM integration this round (headline/hook are
  template/deterministic, but `ContentGenerator` is structured so a
  `TemplateGenerator`/`LLMGenerator` split can be added later without
  touching the rest of the pipeline). Neo4j / a persistent graph database,
  dashboards, a frontend, image generation, scheduler, and automatic
  social posting remain explicitly out of scope.
