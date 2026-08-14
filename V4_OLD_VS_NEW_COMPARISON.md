# Graph Story Intelligence V3 → V4: Old vs New Output Comparison

This compares the two regression stores named explicitly in the V4 spec
(sections 32-33) plus one more (agendawpassion.example.com) to show a
CONTRAST candidate winning over a plain STRENGTH candidate. "V3 (old)" below
reflects V3's actual, documented behavior: a single ranked node list built
directly from `app/insights/ranker.py`'s dict-order/priority-score evidence
selection, with `RELATIONSHIP_FOUND` allowed to produce a headline/hook and
no candidate-generation/selection step at all. "V4 (new)" is the live output
from `python scripts/sample_run.py` against the current codebase.

## cgawatches.com

**V3 (old) — the bug this round exists to fix:**
`product_title` and `product_headline` are generic "exists" fields with no
diagnostic content, but V3's evidence selection had no value-ranking step, so
whichever fields appeared first in `StoreDoctor`'s signal dict became the
evidence backing the graph:

```
Product Title   --SUPPORTS--> Strong Product Page
Product Headline --SUPPORTS--> Strong Product Page
```

The store's actual strong signals — `gallery_image_count=8`,
`has_product_gif=true`, `has_product_page_faq=true`, `benefit_count=8` — were
present in the raw data but never selected, because nothing ranked them above
the generic fields.

**V4 (new) — live output:**

```
story_state: RELATIONSHIP_FOUND
archetype: PATTERN
patterns: [MEDIA_RICH_PRODUCT_PAGE (0.95), FAQ_BENEFITS_MEDIA_COMBO (0.85)]
graph_story.nodes:
  Rich Product Content (DERIVED, derived=True)
  Strong Product Page (STRENGTH)
graph_story.edges:
  Rich Product Content --SUPPORTS--> Strong Product Page
story_fingerprint: 8389283ccc8e45da
headline: None   hook: None   (RELATIONSHIP_FOUND is gated, spec section 20)
publishability: SKIP (insufficient_evidence)
```

`evidence_ranker.score_evidence()` scores `product_title`/`product_headline`
well below `gallery_image_count`/`has_product_gif`/`has_product_page_faq`/
`benefit_count` (verified directly in
`tests/test_low_information_evidence_penalty.py`), and
`product_title`/`product_headline` never appear anywhere in the winning
candidate's evidence (`tests/test_low_information_evidence_penalty.py::test_cgawatches_derived_node_never_led_by_generic_fields`).
The 4 real signals are compressed into one "Rich Product Content" `DERIVED`
node (spec section 16) rather than 4 separate low-value SUPPORTS edges, which
is what let `MEDIA_RICH_PRODUCT_PAGE`/`FAQ_BENEFITS_MEDIA_COMBO` outrank a
plain single-fact strength claim (spec section 15).

Note this store is still classified `RELATIONSHIP_FOUND`/`SKIP` rather than
`STORY_FOUND`/`PUBLISHABLE` — the spec's exact requirement (section 32) was
only that the *wrong evidence* stop winning, not that this fixture must
publish. Publishability V2's stricter multi-threshold gate (section 21)
correctly holds this back until the evidence/graph-quality/candidate-score
thresholds are cleared.

## bettymaewrote.com

**V3 (old) — the bug this round exists to fix:**
Only `product_title` and `product_headline` exist for this store — both
low-information "exists" fields with no real diagnostic content. V3 still let
`RELATIONSHIP_FOUND` states generate a headline/hook, so it would have
surfaced a fabricated:

```
headline: "Strong product page."
```

with no real evidence to justify calling the page "strong" in a socially
meaningful sense.

**V4 (new) — live output:**

```
story_state: RELATIONSHIP_FOUND
archetype: STRENGTH_PROOF
graph_story.nodes:
  Strong Product Page (STRENGTH)
  Product Headline (OBSERVED)
  Product Title (OBSERVED)
headline: None
hook: None
publishability: SKIP (insufficient_evidence)
story_fingerprint: 26dd7efce340addd
```

This matches spec section 33's expected shape exactly:
`{"story_state": "RELATIONSHIP_FOUND", "headline": null, "hook": null,
"publishability": "SKIP"}`. The Headline/Hook Gate (spec section 20,
`app/content/content_generator.py::_NO_HEADLINE_HOOK_STATES`) now includes
`RELATIONSHIP_FOUND`, so no headline is generated regardless of what the
winning candidate's label is — verified directly in
`tests/test_headline_only_for_story_found.py::test_betty_mae_never_gets_a_fabricated_headline`.

## agendawpassion.example.com (contrast-over-strength example)

**V3 (old):** would have ranked nodes by per-node priority score alone; a
plain "Strong Product Page" strength claim could win over a contrast even
when a real, evidenced "Weak Trust Layer" gap existed on the same store,
because V3 had no dedicated contrast-candidate generation/scoring path.

**V4 (new) — live output:**

```
story_state: STORY_FOUND
archetype: CONTRAST
graph_story.nodes:
  Strong Product Page (STRENGTH)
  Weak Trust Layer (WEAKNESS)
graph_story.edges:
  Strong Product Page --CONTRASTS_WITH--> Weak Trust Layer
key_insight: Weak Trust Layer
headline: "Strong product page. Weak trust layer."
hook: "The storefront looks polished, but the trust structure tells another story."
patterns: [STRONG_PRODUCT_PAGE_LOW_TRUST (0.7)]
publishability: PUBLISHABLE (high_evidence_and_story_value)
story_candidate_score: 77.66
```

The CONTRASTS_WITH candidate beat the plain STRENGTH candidate on
`story_candidate_score` (contrast_strength + novelty components), and the
gap/risk side ("Weak Trust Layer") was correctly chosen as the headline-
worthy `primary`/key_insight over the "setup" side ("Strong Product Page"),
per the documented heuristic in `app/graph/story_candidates.py::_contrast_candidates`.
