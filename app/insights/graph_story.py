"""
Graph Story generator.

Picks the 4-7 most meaningful nodes from a store's subgraph and turns them
into a short narrative. Accuracy over visual appeal: nodes are only
included if backed by an actual signal/value from Radar or Doctor.
"""
from __future__ import annotations

import networkx as nx

from app.schemas.graph_schema import NodeType
from app.schemas.insight import GraphStory, GraphStoryNode, PatternMatch
from app.schemas.store import NormalizedStore

MIN_NODES = 4
MAX_NODES = 7


def _candidate_nodes(graph: nx.MultiDiGraph, store: NormalizedStore) -> list[GraphStoryNode]:
    candidates: list[GraphStoryNode] = []

    if store.radar.product_count is not None:
        candidates.append(
            GraphStoryNode(label=f"{store.radar.product_count} Products", source="StoreRadar")
        )
    if store.radar.ads_active:
        label = f"High Ad Activity ({store.radar.ads_count})" if store.radar.ads_count else "Active Ads"
        candidates.append(GraphStoryNode(label=label, source="StoreRadar"))
    if store.radar.category:
        candidates.append(GraphStoryNode(label=store.radar.category, source="StoreRadar"))

    photo_reviews = store.doctor.get("photo_reviews")
    if photo_reviews and photo_reviews.present:
        candidates.append(GraphStoryNode(label="Photo Reviews", source="StoreDoctor"))

    review_app = store.doctor.get("review_app")
    if review_app and review_app.present:
        candidates.append(GraphStoryNode(label="Review App Installed", source="StoreDoctor"))

    refund_policy = store.doctor.get("refund_policy")
    if refund_policy and refund_policy.present is False:
        candidates.append(GraphStoryNode(label="Weak Trust Layer", source="StoreDoctor"))

    product_page_signals = [s for s in store.doctor.group("product_page") if s.present]
    if len(product_page_signals) >= 2:
        candidates.append(GraphStoryNode(label="Strong Product Page", source="StoreDoctor"))

    if store.blueprint.blueprint_available:
        candidates.append(GraphStoryNode(label="Blueprint Insight Available", source="Blueprint"))

    return candidates


def build_graph_story(
    graph: nx.MultiDiGraph,
    store: NormalizedStore,
    patterns: list[PatternMatch],
) -> GraphStory:
    candidates = _candidate_nodes(graph, store)

    if len(candidates) < MIN_NODES:
        # Not enough real signal to tell a confident story — return a low
        # confidence, minimal story rather than padding with invented nodes.
        return GraphStory(
            headline="Limited signal available",
            nodes=candidates,
            summary="Insufficient distinct signals to build a full graph story.",
            evidence=[f"node_count={len(candidates)}"],
            confidence=0.2,
        )

    selected = candidates[:MAX_NODES]

    if patterns:
        top_pattern = max(patterns, key=lambda p: p.confidence * p.social_relevance)
        headline = top_pattern.title
        evidence = list(top_pattern.evidence)
        confidence = round(top_pattern.confidence, 2)
    else:
        headline = f"{store.domain}: {len(selected)} notable signals"
        evidence = [f"node_count={len(selected)}"]
        confidence = 0.4

    summary = " -> ".join(n.label for n in selected)

    return GraphStory(
        headline=headline,
        nodes=selected,
        summary=summary,
        evidence=evidence,
        confidence=confidence,
    )
