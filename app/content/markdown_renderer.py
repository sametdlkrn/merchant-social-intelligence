"""
Markdown export V5 — human-readable rendering of the sanitized ContentOutput
dict (see app/content/publish_sanitizer.py for the shape). Only ever
receives already-sanitized dicts, never raw pipeline objects.

V5 fix (spec sections 1-3): the graph's single source of truth is
`graph_story.nodes` + `graph_story.edges`. Earlier versions zipped the node
LIST in order and assumed edge i connects node i -> node i+1, which
silently inverted direction whenever `_edge_between` matched an edge
regardless of which side was actually `from` vs `to`. This renderer now
walks `edges` directly and always prints `edge["from"] -> edge["relation"]
-> edge["to"]` in that literal order -- it never infers or re-derives
direction from node list order. When several edges share the same
(relation, to) target (e.g. two different evidence facts both SUPPORTS the
same weakness), they're grouped into one block instead of being drawn as a
fabricated linear chain between unrelated node pairs.

V3 change (kept): headline/hook/key_insight can legitimately be None (a
store that is OBSERVATION_ONLY never gets a fabricated headline). This
renderer degrades gracefully instead of printing "# None".
"""
from __future__ import annotations

from typing import Any


def _node_line(node_id: str, nodes_by_id: dict[str, dict]) -> str:
    node = nodes_by_id.get(node_id)
    return node["label"] if node else node_id


def _render_graph_story(sanitized: dict[str, Any]) -> str:
    nodes = sanitized["graph_story"]["nodes"]
    edges = sanitized["graph_story"]["edges"]

    if not nodes:
        return "(not enough evidenced signal to render a graph story)"

    nodes_by_id = {n["id"]: n for n in nodes}

    if not edges:
        # No relationships between these nodes -- list them plainly. Never
        # fabricate a chain that doesn't exist in graph_story.edges.
        return "\n".join(_node_line(n["id"], nodes_by_id) for n in nodes)

    # Group edges by (relation, to) so multiple sources feeding the same
    # target render as one block (spec section 3) instead of an invented
    # linear A->B->C chain that doesn't reflect the real graph shape.
    groups: dict[tuple[str, str], list[str]] = {}
    order: list[tuple[str, str]] = []
    for edge in edges:
        key = (edge["relation"], edge["to"])
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(edge["from"])

    blocks: list[str] = []
    for relation, to_id in order:
        from_ids = groups[(relation, to_id)]
        relation_label = relation.replace("_", " ")
        to_label = _node_line(to_id, nodes_by_id)
        if len(from_ids) == 1:
            blocks.append(f"{_node_line(from_ids[0], nodes_by_id)}\n   ↓ {relation_label}\n{to_label}")
        else:
            source_lines = "\n".join(f"{_node_line(fid, nodes_by_id)}" for fid in from_ids)
            blocks.append(f"{source_lines}\n   ├── {relation_label} ──→ {to_label}")

    return "\n\n".join(blocks)


def _render_node_legend(sanitized: dict[str, Any]) -> str:
    nodes = sanitized["graph_story"]["nodes"]
    if not nodes:
        return ""
    return "\n".join(f"- {n['label']} — {n['semantic_type']}" for n in nodes)


def render_markdown(sanitized: dict[str, Any]) -> str:
    story_state = sanitized["story_state"]
    headline = sanitized["headline"] or f"({story_state}: no headline — not enough evidenced signal yet)"

    lines = [f"# {headline}", ""]

    if sanitized["hook"]:
        lines += [sanitized["hook"], ""]

    lines += [
        "## Graph Story",
        "",
        "```",
        _render_graph_story(sanitized),
        "```",
        "",
    ]

    legend = _render_node_legend(sanitized)
    if legend:
        lines += ["### Nodes", "", legend, ""]

    if sanitized["observations"]:
        lines += ["## Observations", ""]
        lines += [f"- {o}" for o in sanitized["observations"]]
        lines.append("")

    lines += ["## Key Insight", ""]
    lines.append(sanitized["key_insight"] or "(none — this store is observation-only, no diagnosis/strength/weakness found yet)")
    lines.append("")

    if sanitized["recommendations"]:
        lines += ["## Recommendations", ""]
        lines += [f"- {r}" for r in sanitized["recommendations"]]
        lines.append("")

    if sanitized["patterns"]:
        lines += ["## Patterns", ""]
        lines += [f"- {p['pattern_id']} (confidence {p['confidence']})" for p in sanitized["patterns"]]
        lines.append("")

    primary_pattern = sanitized.get("primary_pattern")
    if primary_pattern:
        lines += ["## Primary Pattern", "", f"- {primary_pattern['pattern_id']} (alignment {primary_pattern['alignment_score']})", ""]

    lines += ["## Evidence", ""]
    lines += [f"- {e['field']} = {e['value']}" for e in sanitized["evidence"]] or ["- (none)"]

    publishability_reason = sanitized["publishability_reason"]
    reason_str = (
        f"{publishability_reason['code']} — {publishability_reason['summary']}"
        if isinstance(publishability_reason, dict)
        else str(publishability_reason)
    )

    lines += [
        "",
        "## Scores",
        "",
        f"Story State: {story_state}",
        f"Story Archetype: {sanitized['story_archetype']}",
        f"Social Score: {sanitized['social_score']}",
        f"Graph Quality Score: {sanitized['graph_quality_score']}",
        f"Story Candidate Score: {sanitized['story_candidate_score']}",
        f"Novelty Score: {sanitized['novelty_score']}",
        f"Story-Pattern Alignment Score: {sanitized['story_pattern_alignment_score']}",
        f"Story Tension: {sanitized['story_tension']['score']}"
        + (f" ({sanitized['story_tension']['type']})" if sanitized["story_tension"]["type"] else ""),
        f"Publishability: {sanitized['publishability']} ({reason_str})",
        f"Contradiction Detected: {sanitized['contradiction_detected']}",
        "",
        "## Recommended Formats",
        "",
    ]
    lines += [f"- {platform}: {fmt}" for platform, fmt in sanitized["recommended_format"].items()]
    lines.append("")

    return "\n".join(lines)
