"""
Central schema for graph node/edge types.

Business logic (app/graph/builder.py) should reference these enums rather
than hard-coding string literals, so the graph stays extensible: adding a
new node or edge type is a one-line change here.
"""
from __future__ import annotations

from enum import Enum


class NodeType(str, Enum):
    STORE = "STORE"
    CATEGORY = "CATEGORY"
    COUNTRY = "COUNTRY"
    PRODUCT_PROFILE = "PRODUCT_PROFILE"
    APP = "APP"
    THEME = "THEME"
    AD_SIGNAL = "AD_SIGNAL"
    TRUST_SIGNAL = "TRUST_SIGNAL"
    CONVERSION_SIGNAL = "CONVERSION_SIGNAL"
    PRODUCT_PAGE_SIGNAL = "PRODUCT_PAGE_SIGNAL"
    RISK = "RISK"
    OPPORTUNITY = "OPPORTUNITY"
    PATTERN = "PATTERN"


class EdgeType(str, Enum):
    BELONGS_TO = "BELONGS_TO"          # STORE -> CATEGORY
    LOCATED_IN = "LOCATED_IN"          # STORE -> COUNTRY
    USES = "USES"                      # STORE -> APP
    USES_THEME = "USES_THEME"          # STORE -> THEME
    HAS = "HAS"                        # STORE -> PRODUCT_PROFILE
    RUNS = "RUNS"                      # STORE -> AD_SIGNAL
    HAS_TRUST_SIGNAL = "HAS_TRUST_SIGNAL"
    HAS_CONVERSION_SIGNAL = "HAS_CONVERSION_SIGNAL"
    HAS_PRODUCT_PAGE_SIGNAL = "HAS_PRODUCT_PAGE_SIGNAL"
    HAS_RISK = "HAS_RISK"
    MATCHES_PATTERN = "MATCHES_PATTERN"
    INDICATES = "INDICATES"            # PATTERN -> OPPORTUNITY


# Allowed (source_type, edge_type, target_type) triples.
# The builder validates every edge it creates against this table so a typo
# or a future refactor can't silently create a nonsensical relationship.
ALLOWED_EDGES: set[tuple[NodeType, EdgeType, NodeType]] = {
    (NodeType.STORE, EdgeType.BELONGS_TO, NodeType.CATEGORY),
    (NodeType.STORE, EdgeType.LOCATED_IN, NodeType.COUNTRY),
    (NodeType.STORE, EdgeType.USES, NodeType.APP),
    (NodeType.STORE, EdgeType.USES_THEME, NodeType.THEME),
    (NodeType.STORE, EdgeType.HAS, NodeType.PRODUCT_PROFILE),
    (NodeType.STORE, EdgeType.RUNS, NodeType.AD_SIGNAL),
    (NodeType.STORE, EdgeType.HAS_TRUST_SIGNAL, NodeType.TRUST_SIGNAL),
    (NodeType.STORE, EdgeType.HAS_CONVERSION_SIGNAL, NodeType.CONVERSION_SIGNAL),
    (NodeType.STORE, EdgeType.HAS_PRODUCT_PAGE_SIGNAL, NodeType.PRODUCT_PAGE_SIGNAL),
    (NodeType.STORE, EdgeType.HAS_RISK, NodeType.RISK),
    (NodeType.STORE, EdgeType.MATCHES_PATTERN, NodeType.PATTERN),
    (NodeType.PATTERN, EdgeType.INDICATES, NodeType.OPPORTUNITY),
}
