"""
Renderer-Ready Metadata (V5 spec sections 16-27).

Turns the winning StoryCandidateGraph into the layout/group/style metadata
a future Interactive Intelligence Graph Renderer will need -- WITHOUT ever
producing an x/y coordinate or a hard-coded visual color (spec section 42,
success criterion 9). Everything here is a documented heuristic on top of
data the pipeline already computed (semantic_type, evidence, contrast,
discovered_pattern, edges) -- never a new claim.

Node/edge "render" metadata is purely presentational hinting (group,
importance, depth, emphasis, ...) -- it never substitutes for
`semantic_type` (spec section 17) and never gates story_state/
publishability logic.
"""
from __future__ import annotations

from app.insights.semantic_clusters import classify_field_cluster
from app.schemas.insight import SemanticType

MAX_VISIBLE_NODES = 7
MAX_VISIBLE_EDGES = 8

_GROUP_BY_SEMANTIC_TYPE = {
    SemanticType.STRENGTH: "STRENGTH",
    SemanticType.WEAKNESS: "WEAKNESS",
    SemanticType.PATTERN: "PATTERN",
    SemanticType.RISK: "RISK",
    SemanticType.OPPORTUNITY: "OPPORTUNITY",
    SemanticType.RECOMMENDATION: "RECOMMENDATION",
    SemanticType.CONTEXT: "CONTEXT",
    SemanticType.CATEGORY: "OBSERVATION",
}


def render_group_for(candidate) -> str:
    """One of STORE/OBSERVATION/EVIDENCE/STRENGTH/WEAKNESS/PATTERN/RISK/
    OPPORTUNITY/RECOMMENDATION/CONTEXT (spec section 17). Purely a visual
    grouping hint -- never a substitute for `semantic_type`."""
    if candidate.kind.startswith("evidence:"):
        return "EVIDENCE"
    if candidate.semantic_type == SemanticType.DERIVED:
        return "EVIDENCE"
    if candidate.semantic_type == SemanticType.DIAGNOSIS:
        from app.insights.evidence_engine import effective_valence

        return "WEAKNESS" if effective_valence(candidate) < 0 else "STRENGTH"
    if candidate.semantic_type == SemanticType.INFERENCE:
        return "RISK"
    if candidate.semantic_type == SemanticType.OBSERVED:
        return "OBSERVATION"
    return _GROUP_BY_SEMANTIC_TYPE.get(candidate.semantic_type, "OBSERVATION")


def render_depth_for(candidate) -> int:
    """0=evidence, 1=derived/compressed, 2=diagnosis/strength/weakness,
    3=pattern, 4=social insight tier (recommendation/inference/...) --
    spec section 19, used for a future layered graph layout."""
    if candidate.kind.startswith("evidence:"):
        return 0
    if candidate.semantic_type == SemanticType.DERIVED:
        return 1
    if candidate.semantic_type in (SemanticType.DIAGNOSIS, SemanticType.STRENGTH, SemanticType.WEAKNESS):
        return 2
    if candidate.semantic_type == SemanticType.PATTERN:
        return 3
    return 4


def _compact_label(label: str, limit: int = 24) -> str:
    if len(label) <= limit:
        return label
    return label[: limit - 1].rstrip() + "…"


def _value_label(candidate) -> str | None:
    for fact in candidate.evidence:
        if isinstance(fact.value, (int, float)) and not isinstance(fact.value, bool):
            return str(fact.value)
    return None


def render_node_metadata(winner, candidate) -> dict:
    """Builds the `render` block for one StoryNode (spec section 16-19)."""
    is_primary = winner.primary is not None and candidate.id == winner.primary.id
    in_contrast = winner.contrast is not None and candidate.id in (winner.contrast.left, winner.contrast.right)

    if is_primary:
        importance = 100
    elif in_contrast:
        importance = 85
    elif candidate.semantic_type == SemanticType.DERIVED:
        importance = 80
    elif candidate.semantic_type == SemanticType.PATTERN:
        importance = 90
    elif candidate.kind.startswith("evidence:"):
        # first-listed evidence for a node reads as the "top" evidence
        idx = next((i for i, n in enumerate(winner.nodes) if n.id == candidate.id), len(winner.nodes))
        importance = 70 if idx <= 1 else 45
    elif candidate.semantic_type == SemanticType.CONTEXT:
        importance = 20
    else:
        importance = 55

    emphasis = "high" if (is_primary or in_contrast) else "normal"

    return {
        "group": render_group_for(candidate),
        "importance": importance,
        "depth": render_depth_for(candidate),
        "compact_label": _compact_label(candidate.label),
        "value_label": _value_label(candidate),
        "emphasis": emphasis,
    }


def render_edge_metadata(winner, edge) -> dict:
    """Builds the `render` block for one StoryEdge (spec section 20).
    `animated` is metadata only this round -- no frontend consumes it yet."""
    primary_id = winner.primary.id if winner.primary is not None else None
    touches_primary = primary_id is not None and (edge.from_ == primary_id or edge.to == primary_id)
    is_contrast_edge = edge.relation.value == "CONTRASTS_WITH"
    importance = 100 if touches_primary else 60
    emphasis = "high" if (touches_primary or is_contrast_edge) else "normal"
    return {"importance": importance, "animated": False, "emphasis": emphasis}


def edge_id(edge) -> str:
    return f"e:{edge.from_}:{edge.relation.value}:{edge.to}"


def build_story_path(winner) -> list[str]:
    """
    Spec section 21: the primary NARRATION order (not the whole graph) --
    evidence first, then any derived/compression node, then the
    diagnosis/strength/weakness anchor, then pattern-tier nodes, ordered by
    `render_depth_for` ascending and, within a depth tier, by each node's
    position in `winner.nodes` (which already reflects selection order).
    """
    if winner is None:
        return []
    by_depth: dict[int, list[str]] = {}
    for node in winner.nodes:
        by_depth.setdefault(render_depth_for(node), []).append(node.id)
    path: list[str] = []
    for depth in sorted(by_depth):
        path.extend(by_depth[depth])
    return path


_BEAT_TYPES = (
    "CONTEXT_REVEAL",
    "EVIDENCE_REVEAL",
    "CONNECTION_REVEAL",
    "PATTERN_FORMATION",
    "CONTRAST_REVEAL",
    "INSIGHT_REVEAL",
    "RECOMMENDATION_REVEAL",
    "FINAL_SUMMARY",
)


def build_story_beats(winner) -> list[dict]:
    """Spec sections 22-23: groups the story into narratable "beats" for a
    future motion renderer. Every beat type used here is drawn from the
    documented `_BEAT_TYPES` set."""
    if winner is None:
        return []

    by_depth: dict[int, list[str]] = {}
    for node in winner.nodes:
        by_depth.setdefault(render_depth_for(node), []).append(node.id)

    beats: list[dict] = []
    order = 1

    evidence_ids = by_depth.get(0, [])
    if evidence_ids:
        beats.append({"order": order, "type": "EVIDENCE_REVEAL", "node_ids": evidence_ids})
        order += 1

    derived_ids = by_depth.get(1, [])
    if derived_ids:
        beats.append({"order": order, "type": "PATTERN_FORMATION", "node_ids": derived_ids})
        order += 1

    if winner.contrast is not None:
        beats.append({"order": order, "type": "CONTRAST_REVEAL", "node_ids": [winner.contrast.left, winner.contrast.right]})
        order += 1

    if winner.primary is not None:
        beats.append({"order": order, "type": "INSIGHT_REVEAL", "node_ids": [winner.primary.id]})
        order += 1

    recommendation_ids = [n.id for n in winner.nodes if n.semantic_type == SemanticType.RECOMMENDATION]
    if recommendation_ids:
        beats.append({"order": order, "type": "RECOMMENDATION_REVEAL", "node_ids": recommendation_ids})
        order += 1

    return beats


def build_clusters(winner) -> list[dict]:
    """
    Spec section 24: real semantic-evidence-cluster groupings only -- a
    cluster is only emitted when 2+ nodes in the winning story actually
    share it (never fabricated just to give the renderer "something to
    group").
    """
    if winner is None:
        return []
    by_cluster: dict[str, list[str]] = {}
    for node in winner.nodes:
        clusters_seen_on_node: set[str] = set()
        for fact in node.evidence:
            cluster = classify_field_cluster(fact.field)
            if cluster in clusters_seen_on_node:
                continue
            clusters_seen_on_node.add(cluster)
            by_cluster.setdefault(cluster, [])
            if node.id not in by_cluster[cluster]:
                by_cluster[cluster].append(node.id)

    clusters = []
    for cluster_key, node_ids in by_cluster.items():
        if len(node_ids) >= 2:
            clusters.append(
                {
                    "id": cluster_key.lower(),
                    "label": cluster_key.replace("_", " ").title(),
                    "node_ids": node_ids,
                }
            )
    return clusters


def build_layout_hint(winner) -> dict:
    """
    Spec sections 25-26: a simple heuristic, never a hard x/y coordinate.
      * a real contrast -> "clustered" (two poles)
      * one center node backed by 3+ evidence and little else -> "radial"
      * otherwise (a linear evidence -> pattern -> insight chain) -> "layered"
    """
    if winner is None or not winner.nodes:
        return {"mode": "layered", "direction": "LR", "density": "compact"}

    if winner.contrast is not None:
        mode = "clustered"
    else:
        evidence_count = sum(1 for n in winner.nodes if n.kind.startswith("evidence:"))
        other_count = len(winner.nodes) - evidence_count
        mode = "radial" if evidence_count >= 3 and other_count <= 2 else "layered"

    density = "compact" if len(winner.nodes) <= 5 else "cozy"
    return {"mode": mode, "direction": "LR", "density": density}
