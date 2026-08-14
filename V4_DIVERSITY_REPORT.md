# Graph Story Intelligence V4 — Cross-Store Diversity Report

Generated from `python scripts/sample_run.py` against the 11 fixture stores in
`tests/fixtures/sample_bundles.py` (spec section 34 asks for at least 10; this
run covers all 11 that currently exist). This is a test report, not a
production analytics system, per the explicit "test raporu yeterli" instruction.

## Per-store results

| Store | Story State | Archetype | Fingerprint | Publishability | Graph Quality | Novelty |
|---|---|---|---|---|---|---|
| trusted-quiet.example.com | STORY_FOUND | STRENGTH_PROOF | `026717f017e7ff3e` | SKIP (low_social_value) | 79.5 | 92.5 |
| agendawpassion.example.com | STORY_FOUND | CONTRAST | `2b02106fa79210d2` | PUBLISHABLE (high_evidence_and_story_value) | 87.67 | 92.5 |
| acmebabyco.com | RELATIONSHIP_FOUND | WEAKNESS_DIAGNOSIS | `fe752631ee161a18` | SKIP (insufficient_evidence) | 81.67 | 100.0 |
| cgawatches.com | RELATIONSHIP_FOUND | PATTERN | `8389283ccc8e45da` | SKIP (insufficient_evidence) | 83.0 | 100.0 |
| cozycandles.de | STORY_FOUND | TRUST_GAP | `b99c772e7bf6f92d` | SKIP (low_social_value) | 79.5 | 85.0 |
| tiny-catalog-ads.example.com | STORY_FOUND | ANOMALY | `a1fe3eef97303a8a` | LOW_PRIORITY (high_evidence_and_story_value) | 84.0 | 100.0 |
| bingeknitting.mx | OBSERVATION_ONLY | — | (none) | SKIP (observation_only) | 0.0 | 0.0 |
| luxeboutique.uk | STORY_FOUND | CONTRAST | `b0e64bfad20a6338` | PUBLISHABLE (high_evidence_and_story_value) | 84.67 | 98.5 |
| bettymaewrote.com | RELATIONSHIP_FOUND | STRENGTH_PROOF | `26dd7efce340addd` | SKIP (insufficient_evidence) | 79.5 | 98.5 |
| storefrontnorth.ca | OBSERVATION_ONLY | — | (none) | SKIP (observation_only) | 0.0 | 0.0 |
| quickcart.au | DIAGNOSIS_FOUND | PATTERN | `fceeda79ce2ce337` | SKIP (insufficient_evidence) | 48.83 | 91.0 |

## Fingerprint distribution

9 of 11 stores produced a winning story (2 — bingeknitting.mx, storefrontnorth.ca
— stayed OBSERVATION_ONLY, correctly producing no fingerprint at all rather than
a fabricated one).

- 9/9 fingerprints with a story are **unique** — 0 collisions.
- **Duplicate rate: 0%** (0 of 9 stories share a fingerprint with another store
  in this run).

This directly targets spec success criterion #1: "no repeated fingerprints
across stores."

## Archetype distribution

| Archetype | Count |
|---|---|
| STRENGTH_PROOF | 2 |
| CONTRAST | 2 |
| PATTERN | 2 |
| WEAKNESS_DIAGNOSIS | 1 |
| TRUST_GAP | 1 |
| ANOMALY | 1 |
| (no story) | 2 |

No single archetype dominates the 9 published/near-published stories (max 2/9
= 22%), well under the diversity-penalty threshold (4+ of last 10 triggers a
penalty per `app/graph/novelty_engine.py::archetype_diversity_penalty`).

## Publishability rate

- PUBLISHABLE: 2/11 (18.2%) — agendawpassion.example.com, luxeboutique.uk
- LOW_PRIORITY: 1/11 (9.1%) — tiny-catalog-ads.example.com
- SKIP: 8/11 (72.7%)

This is intentionally conservative: Publishability V2 (spec section 21) now
requires `story_state >= STORY_FOUND`, `evidence_strength`, `graph_quality`,
`story_candidate_score`, and `novelty_score` to all individually clear
thresholds, and `unsupported_claims == 0`. Several stores that would have
published under V3's social-score-only gate (e.g. acmebabyco.com,
cgawatches.com, bettymaewrote.com — all RELATIONSHIP_FOUND) are correctly
held back with an explainable `insufficient_evidence` reason rather than
publishing a thin story.

## Averages (across all 11 stores, including the 2 OBSERVATION_ONLY stores
at 0)

- **Average graph_quality_score: 64.39**
- **Average novelty_score: 78.0**

## Success-criteria check (spec section 35)

1. No repeated fingerprints across stores — **met** (0% duplicate rate above).
2. Low-value evidence never outranks strong evidence — **met**, see
   `V4_OLD_VS_NEW_COMPARISON.md` (cgawatches.com case) and
   `tests/test_low_information_evidence_penalty.py`.
3. Orphan observation nodes never pollute the story — **met**; every
   `graph_story.nodes` list above only contains nodes with a real edge (see
   `tests/test_orphan_node_removal.py`); `product_count`/`category` stayed in
   `observations` for every store except tiny-catalog-ads.example.com, where
   `product_count` legitimately earned an ANOMALY candidate
   (`anomaly_strength >= 0.7`, correlated with high ad activity).
4. Multiple candidates generated, best one selected — **met**, verified per
   store via `result.selection.debug_trace` (see
   `tests/test_story_candidate_ranking.py`).
5. Pattern/contrast prioritized over single-signal stories when present —
   **met**: cgawatches.com's winner is the pattern-derived "Rich Product
   Content" → SUPPORTS → "Strong Product Page" candidate, not a bare
   single-fact strength claim; agendawpassion.example.com/luxeboutique.uk
   both won on CONTRAST candidates over their plain STRENGTH candidates.
6. RELATIONSHIP_FOUND never force-produces headline/hook — **met** for all 3
   RELATIONSHIP_FOUND stores above (acmebabyco.com, cgawatches.com,
   bettymaewrote.com all show `headline: None, hook: None`).
7. Publishability reasons are explainable — **met**, every row above carries
   a documented reason slug from `app/scoring/publishability.py`.
8. No claim ever fabricated without evidence — **met**; every node in every
   `graph_story.nodes` list traces back to real `evidence` (see
   `tests/test_story_candidate_generation.py::test_every_candidate_node_has_real_evidence`
   and `app/graph/story_candidates.py`'s NO EVIDENCE → NO DERIVED NODE guard).
