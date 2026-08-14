import pytest

from app.graph.builder import (
    GraphBuildError,
    add_edge,
    add_node,
    attach_patterns,
    attach_risks,
    build_store_subgraph,
    graph_density_score,
)
from app.insights.insight_engine import generate_insights
from app.schemas.graph_schema import EdgeType, NodeType
from app.scoring.pattern_engine import evaluate_patterns, load_pattern_definitions
from app.utils.normalization import normalize_store
from tests.fixtures.sample_bundles import complete_high_integrity_bundle

PATTERNS_PATH = __import__("pathlib").Path(__file__).resolve().parents[1] / "app" / "config" / "patterns.yaml"


def test_build_store_subgraph_creates_expected_node_types():
    store = normalize_store(complete_high_integrity_bundle())
    graph = build_store_subgraph(store)
    node_types = {data["type"] for _, data in graph.nodes(data=True)}
    assert NodeType.STORE.value in node_types
    assert NodeType.CATEGORY.value in node_types
    assert NodeType.COUNTRY.value in node_types
    assert NodeType.APP.value in node_types
    assert NodeType.TRUST_SIGNAL.value in node_types


def test_invalid_edge_is_rejected():
    import networkx as nx

    graph = nx.MultiDiGraph()
    category_node = add_node(graph, NodeType.CATEGORY, "Apparel")
    country_node = add_node(graph, NodeType.COUNTRY, "US")

    with pytest.raises(GraphBuildError):
        # CATEGORY -> BELONGS_TO -> COUNTRY is not an allowed edge triple.
        add_edge(graph, category_node, EdgeType.BELONGS_TO, country_node)


def test_graph_density_score_is_bounded():
    store = normalize_store(complete_high_integrity_bundle())
    graph = build_store_subgraph(store)
    score = graph_density_score(graph, store.store_id)
    assert 0 <= score <= 100


def test_attach_patterns_creates_pattern_and_opportunity_nodes():
    store = normalize_store(complete_high_integrity_bundle())
    graph = build_store_subgraph(store)
    pattern_defs = load_pattern_definitions(PATTERNS_PATH)
    patterns = evaluate_patterns(store, pattern_defs)
    assert patterns, "fixture should match at least one pattern"

    attach_patterns(graph, store, patterns)

    node_types = {data["type"] for _, data in graph.nodes(data=True)}
    assert NodeType.PATTERN.value in node_types
    assert NodeType.OPPORTUNITY.value in node_types

    edge_types = {data["type"] for _, _, data in graph.edges(data=True)}
    assert EdgeType.MATCHES_PATTERN.value in edge_types
    assert EdgeType.INDICATES.value in edge_types


def test_attach_risks_creates_risk_nodes_from_diagnosed_insights():
    store = normalize_store(complete_high_integrity_bundle())
    graph = build_store_subgraph(store)
    pattern_defs = load_pattern_definitions(PATTERNS_PATH)
    patterns = evaluate_patterns(store, pattern_defs)
    insights = generate_insights(store, patterns)
    assert any(i.type.value == "DIAGNOSED" for i in insights), "fixture should produce a DIAGNOSED insight"

    attach_risks(graph, store, insights)

    node_types = {data["type"] for _, data in graph.nodes(data=True)}
    assert NodeType.RISK.value in node_types

    edge_types = {data["type"] for _, _, data in graph.edges(data=True)}
    assert EdgeType.HAS_RISK.value in edge_types
