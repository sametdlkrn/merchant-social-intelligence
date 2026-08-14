"""
Sample/offline run — exercises the full V4 "Story Intelligence" pipeline
(normalize -> graph -> patterns -> evidenced+ranked candidates ->
contradiction detection -> contrast detection -> multi-evidence pattern
discovery -> story candidate generation -> novelty/duplicate/diversity
scoring -> best-story selection -> story state -> graph quality -> social
score -> publishability V2 -> headline/hook -> sanitize -> export) against
the mock fixtures in tests/fixtures, with NO network calls and NO Merchant
Intelligence API key required.

Includes the two V4 regression fixtures called out by spec sections 32-33:
  * cgawatches.com    -> the ranking engine must prefer real diagnostic
                          evidence (gallery/gif/FAQ/benefits) over generic
                          "exists" fields, and should surface the
                          MEDIA_RICH_PRODUCT_PAGE pattern as "Rich Product
                          Content" when it beats a single-signal story.
  * bettymaewrote.com -> only low-information evidence exists (product
                          title/headline) -> RELATIONSHIP_FOUND at best,
                          headline=null, hook=null, publishability=SKIP.

Run with:
    python scripts/sample_run.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config.settings import load_settings
from app.content.content_generator import generate_content
from app.content.exporter import export_store_content
from app.content.publish_sanitizer import sanitize_for_publish
from app.graph.builder import attach_patterns, attach_risks, build_store_subgraph, graph_density_score
from app.graph.contrast_engine import detect_contrasts
from app.graph.novelty_engine import record_story
from app.graph.story_selector import select_best_story
from app.graph.story_state import compute_story_state
from app.graph.story_tension import compute_story_tension
from app.insights.contradiction_detector import detect_and_resolve
from app.insights.evidence_engine import build_candidates
from app.insights.insight_engine import generate_insights
from app.scoring.graph_quality import compute_graph_quality_score
from app.scoring.pattern_discovery import discover_patterns
from app.scoring.pattern_engine import evaluate_patterns, load_pattern_definitions
from app.scoring.publishability import (
    classify_publishability_v2,
    describe_publishability_reason,
    load_publishability_bands,
    load_publishability_v2_thresholds,
)
from app.scoring.social_score import compute_social_score, load_social_score_weights
from app.scoring.story_candidate_score import load_story_candidate_score_config
from app.utils.logging_utils import configure_logging, timed_run
from app.utils.normalization import normalize_store
from app.utils.pilot_selection import select_pilot_stores
from tests.fixtures.sample_bundles import (
    acmebabyco_com_bundle,
    bettymaewrote_com_bundle,
    bingeknitting_mx_bundle,
    blueprint_real_insight_bundle,
    cgawatches_com_bundle,
    complete_high_integrity_bundle,
    cozycandles_de_bundle,
    dromedairy_us_bundle,
    high_trust_low_social_bundle,
    luxeboutique_uk_bundle,
    quickcart_au_bundle,
    soulfireclothing_com_bundle,
    storefrontnorth_ca_bundle,
)


def main() -> None:
    configure_logging()
    settings = load_settings()
    pattern_defs = load_pattern_definitions(settings.patterns_config)
    weights = load_social_score_weights(settings.social_score_config)
    bands = load_publishability_bands(settings.publishability_config)
    v2_thresholds = load_publishability_v2_thresholds(settings.publishability_config)
    candidate_score_config = load_story_candidate_score_config(settings.story_candidate_score_config)

    # A fresh history file per run so this sample script's own output is
    # reproducible in isolation -- main.py uses settings.story_history_path
    # (the real, persistent one) instead.
    history_path = settings.exports_dir.parent / "data" / "sample_run_history.json"
    if history_path.exists():
        history_path.unlink()

    bundles = [
        complete_high_integrity_bundle(),
        high_trust_low_social_bundle(),
        blueprint_real_insight_bundle(),
        bingeknitting_mx_bundle(),
        acmebabyco_com_bundle(),
        cgawatches_com_bundle(),
        bettymaewrote_com_bundle(),
        storefrontnorth_ca_bundle(),
        luxeboutique_uk_bundle(),
        quickcart_au_bundle(),
        cozycandles_de_bundle(),
        soulfireclothing_com_bundle(),
        dromedairy_us_bundle(),
    ]

    with timed_run() as report:
        normalized = [normalize_store(b) for b in bundles]
        report.stores_fetched = len(normalized)

        pilot_stores = select_pilot_stores(normalized, limit=20)
        report.stores_eligible = len(pilot_stores)

        for store in pilot_stores:
            graph = build_store_subgraph(store)
            patterns = evaluate_patterns(store, pattern_defs)
            attach_patterns(graph, store, patterns)

            insights = generate_insights(store, patterns)
            attach_risks(graph, store, insights)
            graph_density_score(graph, store.store_id)

            candidates = build_candidates(store, patterns)
            resolved, contradictions = detect_and_resolve(candidates)

            discovered_patterns = discover_patterns(store)
            contrasts = detect_contrasts(resolved)

            selection = select_best_story(store, resolved, contrasts, discovered_patterns, history_path, candidate_score_config)
            winner = selection.winner

            nodes = winner.nodes if winner else []
            edges = winner.edges if winner else []
            trace = winner.trace if winner else []

            story_state = compute_story_state(resolved, edges)
            tension = compute_story_tension([winner.contrast] if winner and winner.contrast else [])
            graph_quality_score = compute_graph_quality_score(nodes, edges, trace, contradictions)

            evidence_strength = round(sum(n.evidence_quality for n in nodes) / len(nodes) * 100, 2) if nodes else 0.0
            unsupported_claims = sum(1 for n in nodes if not n.evidence)

            store.social_score = compute_social_score(
                store, patterns, nodes, winner.primary if winner else None, tension, contrasts, trace, weights
            )
            has_pattern_or_contrast = winner is not None and (winner.contrast is not None or winner.discovered_pattern is not None)

            publishability, publishability_reason = classify_publishability_v2(
                story_state_value=story_state.value,
                social_score=store.social_score,
                graph_quality_score=graph_quality_score,
                evidence_strength=evidence_strength,
                story_candidate_score=selection.story_candidate_score,
                novelty_score=selection.novelty_score,
                unsupported_claims=unsupported_claims,
                contradiction_detected=bool(contradictions),
                bands=bands,
                thresholds=v2_thresholds,
                has_pattern_or_contrast=has_pattern_or_contrast,
            )
            publishability_reason_detail = describe_publishability_reason(
                publishability_reason,
                {
                    "story_candidate_score": selection.story_candidate_score,
                    "graph_quality_score": graph_quality_score,
                    "novelty_score": selection.novelty_score,
                    "social_score": store.social_score,
                },
            )

            content = generate_content(
                store,
                patterns,
                resolved,
                winner,
                story_state,
                tension,
                store.social_score,
                graph_quality_score,
                selection.story_candidate_score,
                selection.novelty_score,
                discovered_patterns,
                publishability,
                publishability_reason,
                contradiction_detected=bool(contradictions),
                publishability_reason_detail=publishability_reason_detail,
            )
            sanitized = sanitize_for_publish(content)
            json_path, md_path = export_store_content(sanitized, settings.exports_dir)

            record_story(history_path, store=store.domain, fingerprint=content.story_fingerprint, archetype=content.story_archetype)

            print(f"\n=== {store.domain} ===")
            print(f"data_completeness_score={store.data_completeness_score}")
            print(f"story_state={story_state.value}  archetype={content.story_archetype}")
            print(
                f"social_score={store.social_score}  graph_quality_score={graph_quality_score}  "
                f"story_candidate_score={selection.story_candidate_score}  novelty_score={selection.novelty_score}  "
                f"story_pattern_alignment={content.story_pattern_alignment_score}"
            )
            print(f"publishability={publishability} ({publishability_reason_detail['code']}: {publishability_reason_detail['summary']})")
            print(f"contradictions={[c.reason for c in contradictions]}")
            print(f"headline: {sanitized['headline']}")
            print(f"hook: {sanitized['hook']}")
            print(f"key_insight: {sanitized['key_insight']}")
            print(f"primary_pattern: {sanitized['primary_pattern']}")
            print(f"secondary_patterns: {sanitized['secondary_patterns']}")
            print(f"patterns: {sanitized['patterns']}")
            print(f"observations: {sanitized['observations']}")
            print(f"recommendations: {sanitized['recommendations']}")
            print(f"graph_story.nodes: {[(n['label'], n['semantic_type'], n['derived']) for n in sanitized['graph_story']['nodes']]}")
            print(f"graph_story.edges: {[(e['from'], e['relation'], e['to']) for e in sanitized['graph_story']['edges']]}")
            print(f"story_path: {sanitized['graph_story']['story_path']}")
            print(f"story_beats: {[b['type'] for b in sanitized['graph_story']['story_beats']]}")
            print(f"clusters: {[c['label'] for c in sanitized['graph_story']['clusters']]}")
            print(f"layout_hint: {sanitized['graph_story']['layout_hint']}")
            print(f"story_fingerprint: {sanitized['story_fingerprint']}")
            print(f"exported -> {json_path}, {md_path}")

            report.stores_processed += 1
            if nodes:
                report.graph_stories_created += 1

    print("\n--- run report ---")
    print(report.to_json())


if __name__ == "__main__":
    main()
