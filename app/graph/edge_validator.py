"""
Edge direction validation (spec section 6).

Every candidate edge is checked here BEFORE it can enter a Graph Story:
  1. source semantic type
  2. target semantic type
  3. relation
  4. direction (checked via the compatibility matrix, which is directional)
  5. evidence (both sides must have real evidence)

Rejected edges are never silently dropped — they're returned as a
structured debug trace (spec section 26) with a `reason`, so a developer
can see exactly why an edge like "RECOMMENDATION -> INDICATES -> STRENGTH"
never made it into the story. This trace never reaches public output —
see app/content/publish_sanitizer.py, which has no code path that reads
from it.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.graph.edge_compatibility import is_allowed
from app.insights.evidence_engine import StoryCandidate
from app.schemas.insight import RelationType, StoryEdge


@dataclass
class EdgeValidationTrace:
    from_id: str
    relation: RelationType
    to_id: str
    status: str  # "ACCEPTED" | "REJECTED"
    reason: str


def validate_edge(
    source: StoryCandidate, relation: RelationType, target: StoryCandidate, base_confidence: float = 0.8
) -> tuple[StoryEdge | None, EdgeValidationTrace]:
    if not source.evidence or not target.evidence:
        reason = "missing evidence on one or both sides"
        return None, EdgeValidationTrace(source.id, relation, target.id, "REJECTED", reason)

    if not is_allowed(source.semantic_type, relation, target.semantic_type):
        reason = f"{source.semantic_type.value} cannot {relation.value} {target.semantic_type.value}"
        return None, EdgeValidationTrace(source.id, relation, target.id, "REJECTED", reason)

    confidence = round(base_confidence * min(source.confidence, target.confidence), 2)
    edge = StoryEdge(from_=source.id, relation=relation, to=target.id, confidence=confidence, reason="validated")
    return edge, EdgeValidationTrace(source.id, relation, target.id, "ACCEPTED", "valid semantic + evidenced")


def validate_edges(
    candidate_edges: list[tuple[StoryCandidate, RelationType, StoryCandidate]],
) -> tuple[list[StoryEdge], list[EdgeValidationTrace]]:
    accepted: list[StoryEdge] = []
    trace: list[EdgeValidationTrace] = []
    for source, relation, target in candidate_edges:
        edge, entry = validate_edge(source, relation, target)
        trace.append(entry)
        if edge is not None:
            accepted.append(edge)
    return accepted, trace
