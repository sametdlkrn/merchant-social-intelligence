"""
Graph builder — NetworkX-based, in-memory.

Builds one MultiDiGraph per run (or per store, via build_store_subgraph).
Node ids are namespaced by type to avoid collisions, e.g. "CATEGORY:apparel".
Every edge is validated against app.schemas.graph_schema.ALLOWED_EDGES.

Neo4j / a persistent graph DB is deliberately out of scope for this first
release (see README, Phase constraints) — this module is written so a
future Neo4j exporter can walk the same node/edge model.
"""
from __future__ import annotations

import networkx as nx

from app.schemas.graph_schema import ALLOWED_EDGES, EdgeType, NodeType
from app.schemas.store import NormalizedStore


def _node_id(node_type: NodeType, key: str) -> str:
    return f"{node_type.value}:{key}"


class GraphBuildError(ValueError):
    pass


def add_node(graph: nx.MultiDiGraph, node_type: NodeType, key: str, **attrs) -> str:
    node_id = _node_id(node_type, key)
    if node_id not in graph:
        graph.add_node(node_id, type=node_type.value, key=key, **attrs)
    return node_id


def add_edge(
    graph: nx.MultiDiGraph,
    source_id: str,
    edge_type: EdgeType,
    target_id: str,
    **attrs,
) -> None:
    source_type = NodeType(graph.nodes[source_id]["type"])
    target_type = NodeType(graph.nodes[target_id]["type"])
    if (source_type, edge_type, target_type) not in ALLOWED_EDGES:
        raise GraphBuildError(
            f"Edge {source_type} -{edge_type}-> {target_type} is not in ALLOWED_EDGES"
        )
    graph.add_edge(source_id, target_id, type=edge_type.value, **attrs)


def build_store_subgraph(store: NormalizedStore) -> nx.MultiDiGraph:
    """Builds the graph slice for a single store: STORE node + its direct relations."""
    graph = nx.MultiDiGraph()
    store_node = add_node(graph, NodeType.STORE, store.store_id, domain=store.domain)

    radar = store.radar
    if radar.category:
        cat_node = add_node(graph, NodeType.CATEGORY, radar.category)
        add_edge(graph, store_node, EdgeType.BELONGS_TO, cat_node)

    if radar.country:
        country_node = add_node(graph, NodeType.COUNTRY, radar.country)
        add_edge(graph, store_node, EdgeType.LOCATED_IN, country_node)

    for app_name in radar.apps:
        app_node = add_node(graph, NodeType.APP, app_name)
        add_edge(graph, store_node, EdgeType.USES, app_node)

    if radar.theme:
        theme_node = add_node(graph, NodeType.THEME, radar.theme)
        add_edge(graph, store_node, EdgeType.USES_THEME, theme_node)

    if radar.product_count is not None:
        pp_node = add_node(
            graph, NodeType.PRODUCT_PROFILE, f"{store.store_id}:products", product_count=radar.product_count
        )
        add_edge(graph, store_node, EdgeType.HAS, pp_node)

    if radar.ads_active:
        ad_node = add_node(
            graph, NodeType.AD_SIGNAL, f"{store.store_id}:ads", ads_count=radar.ads_count
        )
        add_edge(graph, store_node, EdgeType.RUNS, ad_node)

    for signal in store.doctor.signals:
        if signal.group == "policy_trust":
            node_type, edge_type = NodeType.TRUST_SIGNAL, EdgeType.HAS_TRUST_SIGNAL
        elif signal.group == "contact_conversion":
            node_type, edge_type = NodeType.CONVERSION_SIGNAL, EdgeType.HAS_CONVERSION_SIGNAL
        elif signal.group == "product_page":
            node_type, edge_type = NodeType.PRODUCT_PAGE_SIGNAL, EdgeType.HAS_PRODUCT_PAGE_SIGNAL
        else:
            continue  # technical_ux signals feed scoring but aren't graphed in v1

        signal_node = add_node(
            graph,
            node_type,
            f"{store.store_id}:{signal.name}",
            signal_name=signal.name,
            present=signal.present,
        )
        add_edge(graph, store_node, edge_type, signal_node)

    return graph


def attach_patterns(graph: nx.MultiDiGraph, store: NormalizedStore, patterns: list) -> None:
    """
    Attaches STORE -> MATCHES_PATTERN -> PATTERN, and PATTERN -> INDICATES ->
    OPPORTUNITY for each matched pattern (per the graph model's
    PATTERN -> INDICATES -> OPPORTUNITY edge). `patterns` is a list of
    app.schemas.insight.PatternMatch.
    """
    store_node = _node_id(NodeType.STORE, store.store_id)
    for pattern in patterns:
        pattern_node = add_node(graph, NodeType.PATTERN, pattern.id, title=pattern.title)
        add_edge(graph, store_node, EdgeType.MATCHES_PATTERN, pattern_node)

        opportunity_node = add_node(
            graph,
            NodeType.OPPORTUNITY,
            f"{store.store_id}:{pattern.id}",
            title=f"Content opportunity: {pattern.title}",
            social_relevance=pattern.social_relevance,
        )
        add_edge(graph, pattern_node, EdgeType.INDICATES, opportunity_node)


def attach_risks(graph: nx.MultiDiGraph, store: NormalizedStore, insights: list) -> None:
    """
    Attaches STORE -> HAS_RISK -> RISK for each DIAGNOSED insight (a
    DIAGNOSED insight is, by definition, a health/risk judgement — see
    app/insights/insight_engine.py). `insights` is a list of
    app.schemas.insight.Insight.
    """
    store_node = _node_id(NodeType.STORE, store.store_id)
    for insight in insights:
        if insight.type.value != "DIAGNOSED":
            continue
        risk_node = add_node(
            graph,
            NodeType.RISK,
            f"{store.store_id}:{insight.title}",
            title=insight.title,
            evidence=list(insight.evidence),
        )
        add_edge(graph, store_node, EdgeType.HAS_RISK, risk_node)


def graph_density_score(graph: nx.MultiDiGraph, store_id: str) -> float:
    """
    0-100 heuristic: how rich is this store's neighborhood relative to a
    reasonable "full" profile (roughly 12 possible direct relation types).
    """
    store_node = _node_id(NodeType.STORE, store_id)
    if store_node not in graph:
        return 0.0
    degree = graph.out_degree(store_node)
    expected_max = 12
    return round(min(degree / expected_max, 1.0) * 100, 2)


def summarize_subgraph(graph: nx.MultiDiGraph) -> dict:
    node_types = sorted({data["type"] for _, data in graph.nodes(data=True)})
    return {
        "node_count": graph.number_of_nodes(),
        "edge_count": graph.number_of_edges(),
        "node_types": node_types,
    }
