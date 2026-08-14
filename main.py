"""
merchant-social-intelligence CLI entrypoint.

    python main.py --limit 20

Pipeline (read-only against Merchant Intelligence) — V4 "Story
Intelligence" order (spec section 36):

  CORRECT GRAPH -> MULTIPLE STORY CANDIDATES -> EVIDENCE RANKING
  -> PATTERN / CONTRAST -> NOVELTY -> BEST STORY

  1. Fetch candidate store bundles (Radar + Doctor + Blueprint) from the API.
  2. Normalize + score data completeness; select the pilot dataset (<=50).
  3. Build a per-store graph slice (physical STORE graph — app/graph/builder.py,
     unchanged since V1).
  4. Detect patterns; build the evidenced, semantically-classified,
     ranked/suppressed candidate pool (app/insights/evidence_engine.py +
     app/insights/evidence_ranker.py).
  5. Detect + resolve contradictions, detect contrasts, discover
     multi-evidence patterns (app/scoring/pattern_discovery.py).
  6. Generate several independent story candidates and pick the single
     best one by story_candidate_score, factoring in novelty/duplicate/
     diversity penalties (app/graph/story_candidates.py,
     app/graph/story_selector.py, app/scoring/story_candidate_score.py,
     app/graph/novelty_engine.py).
  7. Compute story_state, graph_quality_score, social_score, and
     publishability V2 (with an explainable reason).
  8. Generate headline/hook only once a real story was found, sanitize,
     and export JSON + Markdown.
  9. Record the winning story's fingerprint/archetype into the local
     novelty history so future runs are aware of it.

No write operations are ever issued against the Merchant Intelligence API,
and nothing here posts to any social platform.
"""
from __future__ import annotations

import argparse
import logging

from app.clients.merchant_intelligence import (
    MerchantIntelligenceAPIError,
    MerchantIntelligenceClient,
)
from app.api.store_selector import fetch_candidate_bundles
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
from app.utils.pilot_selection import DEFAULT_PILOT_STORES, MAX_PILOT_STORES, select_pilot_stores

logger = logging.getLogger("merchant_social_intelligence.main")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merchant Social Intelligence pipeline (read-only).")
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_PILOT_STORES,
        help=f"Max stores to pull into the pilot dataset (default {DEFAULT_PILOT_STORES}, hard cap {MAX_PILOT_STORES}).",
    )
    parser.add_argument(
        "--fetch-limit",
        type=int,
        default=None,
        help="How many candidate stores to request from the API before filtering (default: 3x --limit).",
    )
    return parser.parse_args()


def process_store(store, pattern_defs, weights, bands, v2_thresholds, candidate_score_config, history_path, exports_dir, report) -> None:
    graph = build_store_subgraph(store)
    patterns = evaluate_patterns(store, pattern_defs)
    attach_patterns(graph, store, patterns)

    insights = generate_insights(store, patterns)
    attach_risks(graph, store, insights)
    graph_density_score(graph, store.store_id)  # physical-graph density, unchanged from V1-V3

    candidates = build_candidates(store, patterns)
    resolved, contradictions = detect_and_resolve(candidates)

    discovered_patterns = discover_patterns(store)
    contrasts = detect_contrasts(resolved)

    selection = select_best_story(store, resolved, contrasts, discovered_patterns, history_path, candidate_score_config)
    winner = selection.winner

    nodes = winner.nodes if winner else []
    edges = winner.edges if winner else []
    trace = winner.trace if winner else []

    # See tests/pipeline_helper.py for why `resolved` (not the tightened
    # graph node list) drives NO_DATA/OBSERVATION_ONLY classification.
    story_state = compute_story_state(resolved, edges)
    tension = compute_story_tension([winner.contrast] if winner and winner.contrast else [])
    graph_quality_score = compute_graph_quality_score(nodes, edges, trace, contradictions)

    evidence_strength = round(sum(n.evidence_quality for n in nodes) / len(nodes) * 100, 2) if nodes else 0.0
    unsupported_claims = sum(1 for n in nodes if not n.evidence)

    store.social_score = compute_social_score(
        store, patterns, nodes, winner.primary if winner else None, tension, contrasts, trace, weights
    )
    store.graph.node_count = graph.number_of_nodes()
    store.graph.edge_count = graph.number_of_edges()
    store.graph.node_types = sorted({d["type"] for _, d in graph.nodes(data=True)})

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
    json_path, md_path = export_store_content(sanitized, exports_dir)

    record_story(history_path, store=store.domain, fingerprint=content.story_fingerprint, archetype=content.story_archetype)

    if nodes:
        report.graph_stories_created += 1

    logger.info(
        "Processed %s -> story_state=%s, archetype=%s, social_score=%s, graph_quality=%s, "
        "story_candidate_score=%s, novelty=%s, publishability=%s (%s), contradictions=%s, exported=%s/%s",
        store.domain,
        story_state.value,
        content.story_archetype,
        store.social_score,
        graph_quality_score,
        selection.story_candidate_score,
        selection.novelty_score,
        publishability,
        publishability_reason,
        len(contradictions),
        json_path.name,
        md_path.name,
    )


def run(limit: int, fetch_limit: int | None) -> None:
    configure_logging()
    settings = load_settings()
    pattern_defs = load_pattern_definitions(settings.patterns_config)
    weights = load_social_score_weights(settings.social_score_config)
    bands = load_publishability_bands(settings.publishability_config)
    v2_thresholds = load_publishability_v2_thresholds(settings.publishability_config)
    candidate_score_config = load_story_candidate_score_config(settings.story_candidate_score_config)

    fetch_limit = fetch_limit or min(limit * 3, MAX_PILOT_STORES * 3)

    with timed_run() as report:
        try:
            with MerchantIntelligenceClient(settings) as client:
                bundles, fetch_errors = fetch_candidate_bundles(client, settings, fetch_limit)
        except MerchantIntelligenceAPIError as exc:
            logger.error("Could not reach Merchant Intelligence API: %s", exc)
            report.errors.append(str(exc))
            print(report.to_json())
            return

        report.stores_fetched = len(bundles)
        report.errors.extend(f"{store_id}: {msg}" for store_id, msg in fetch_errors)

        normalized = [normalize_store(b) for b in bundles]
        pilot_stores = select_pilot_stores(normalized, limit)
        report.stores_eligible = len(pilot_stores)

        for store in pilot_stores:
            try:
                process_store(
                    store, pattern_defs, weights, bands, v2_thresholds, candidate_score_config,
                    settings.story_history_path, settings.exports_dir, report,
                )
                report.stores_processed += 1
            except Exception as exc:  # noqa: BLE001 - keep the run going for other stores
                logger.exception("Failed processing store %s", store.store_id)
                report.errors.append(f"{store.store_id}: {exc}")
                report.stores_skipped += 1

    print(report.to_json())


def main() -> None:
    args = parse_args()
    run(limit=args.limit, fetch_limit=args.fetch_limit)


if __name__ == "__main__":
    main()
