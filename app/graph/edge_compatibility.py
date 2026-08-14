"""
Central edge compatibility matrix (spec section 5).

Defines which (source_semantic_type, relation, target_semantic_type)
triples are valid. Anything not listed here is invalid by default — a
closed-world list, same philosophy as
app/schemas/graph_schema.py::ALLOWED_EDGES for the physical STORE graph.

This is what makes "RECOMMENDATION -> INDICATES -> STRENGTH" structurally
impossible rather than just "not currently generated": app/graph/edge_validator.py
checks every candidate edge against this table before it's allowed into a
Graph Story.
"""
from __future__ import annotations

from app.schemas.insight import RelationType, SemanticType

ST = SemanticType
RT = RelationType

ALLOWED_SEMANTIC_EDGES: set[tuple[SemanticType, RelationType, SemanticType]] = {
    # An observed fact can support a diagnosis / strength / weakness / risk.
    (ST.OBSERVED, RT.SUPPORTS, ST.DIAGNOSIS),
    (ST.OBSERVED, RT.SUPPORTS, ST.STRENGTH),
    (ST.OBSERVED, RT.SUPPORTS, ST.WEAKNESS),
    (ST.OBSERVED, RT.SUPPORTS, ST.RISK),
    (ST.OBSERVED, RT.EVIDENCED_BY, ST.DIAGNOSIS),
    (ST.OBSERVED, RT.BELONGS_TO, ST.CATEGORY),
    (ST.OBSERVED, RT.USES, ST.CONTEXT),
    (ST.OBSERVED, RT.HAS, ST.CONTEXT),
    # A diagnosis can indicate a risk/opportunity, or recommend a fix.
    (ST.DIAGNOSIS, RT.INDICATES, ST.RISK),
    (ST.DIAGNOSIS, RT.INDICATES, ST.OPPORTUNITY),
    (ST.DIAGNOSIS, RT.RECOMMENDS, ST.RECOMMENDATION),
    (ST.DIAGNOSIS, RT.REQUIRES_ACTION, ST.RECOMMENDATION),
    (ST.DIAGNOSIS, RT.MAY_CAUSE, ST.RISK),
    (ST.DIAGNOSIS, RT.CONTRASTS_WITH, ST.DIAGNOSIS),
    # A weakness can recommend/require a fix, may cause a risk, and
    # contrasts with a strength.
    (ST.WEAKNESS, RT.RECOMMENDS, ST.RECOMMENDATION),
    (ST.WEAKNESS, RT.REQUIRES_ACTION, ST.RECOMMENDATION),
    (ST.WEAKNESS, RT.MAY_CAUSE, ST.RISK),
    (ST.WEAKNESS, RT.CONTRASTS_WITH, ST.STRENGTH),
    (ST.STRENGTH, RT.CONTRASTS_WITH, ST.WEAKNESS),
    # A Blueprint-sourced DIAGNOSIS (Blueprint never emits STRENGTH/
    # WEAKNESS directly — see app/insights/blueprint_classifier.py) can
    # still contrast with a StoreDoctor-sourced STRENGTH/WEAKNESS on a
    # different dimension (e.g. "strong product page" vs. a Blueprint
    # diagnosis that reads as a trust gap).
    (ST.STRENGTH, RT.CONTRASTS_WITH, ST.DIAGNOSIS),
    (ST.DIAGNOSIS, RT.CONTRASTS_WITH, ST.STRENGTH),
    (ST.WEAKNESS, RT.CONTRASTS_WITH, ST.DIAGNOSIS),
    (ST.DIAGNOSIS, RT.CONTRASTS_WITH, ST.WEAKNESS),
    # A strength can strengthen an opportunity, or be weakened by a
    # co-occurring weakness/risk (asymmetric phrasing of the same fact).
    (ST.STRENGTH, RT.STRENGTHENS, ST.OPPORTUNITY),
    (ST.WEAKNESS, RT.WEAKENS, ST.STRENGTH),
    (ST.WEAKNESS, RT.WEAKENS, ST.OPPORTUNITY),
    # Patterns indicate risk/opportunity; anomaly-derived correlations.
    (ST.PATTERN, RT.INDICATES, ST.OPPORTUNITY),
    (ST.PATTERN, RT.INDICATES, ST.RISK),
    (ST.OBSERVED, RT.CORRELATES_WITH, ST.OBSERVED),
    (ST.OBSERVED, RT.CORRELATES_WITH, ST.PATTERN),
    # Inferences are always downstream of a diagnosis/weakness/risk they
    # were derived from.
    (ST.DIAGNOSIS, RT.MAY_CAUSE, ST.INFERENCE),
    (ST.WEAKNESS, RT.MAY_CAUSE, ST.INFERENCE),
    (ST.RISK, RT.MAY_CAUSE, ST.INFERENCE),
    # Generic contextual/relatedness links (used sparingly).
    (ST.CONTEXT, RT.RELATED_TO, ST.DIAGNOSIS),
    (ST.CONTEXT, RT.RELATED_TO, ST.OBSERVED),

    # V4 (spec sections 16-17): a DERIVED node is a multi-evidence
    # compression of several corroborating OBSERVED facts. It can itself
    # support a strength/weakness/diagnosis, contrast with one, or anchor
    # a recommendation -- same relations a DIAGNOSIS/STRENGTH/WEAKNESS
    # node gets, since a derived node IS a (compressed) diagnostic claim.
    (ST.OBSERVED, RT.SUPPORTS, ST.DERIVED),
    (ST.DERIVED, RT.SUPPORTS, ST.STRENGTH),
    (ST.DERIVED, RT.SUPPORTS, ST.WEAKNESS),
    (ST.DERIVED, RT.SUPPORTS, ST.DIAGNOSIS),
    (ST.DERIVED, RT.CONTRASTS_WITH, ST.STRENGTH),
    (ST.DERIVED, RT.CONTRASTS_WITH, ST.WEAKNESS),
    (ST.DERIVED, RT.CONTRASTS_WITH, ST.DIAGNOSIS),
    (ST.STRENGTH, RT.CONTRASTS_WITH, ST.DERIVED),
    (ST.WEAKNESS, RT.CONTRASTS_WITH, ST.DERIVED),
    (ST.DIAGNOSIS, RT.CONTRASTS_WITH, ST.DERIVED),
    (ST.DERIVED, RT.RECOMMENDS, ST.RECOMMENDATION),
    (ST.DERIVED, RT.REQUIRES_ACTION, ST.RECOMMENDATION),
    (ST.DERIVED, RT.INDICATES, ST.RISK),
    (ST.DERIVED, RT.INDICATES, ST.OPPORTUNITY),
}

# Explicitly documented as invalid (spec section 5) — kept here as
# documentation only; anything not in ALLOWED_SEMANTIC_EDGES is already
# rejected, this set is never consulted by the validator, it just makes
# the intent readable in code review / grep.
EXPLICITLY_INVALID_EXAMPLES: set[tuple[SemanticType, RelationType, SemanticType]] = {
    (ST.RECOMMENDATION, RT.INDICATES, ST.STRENGTH),
    (ST.RECOMMENDATION, RT.INDICATES, ST.WEAKNESS),
    (ST.RECOMMENDATION, RT.SUPPORTS, ST.OBSERVED),
}


def is_allowed(source_type: SemanticType, relation: RelationType, target_type: SemanticType) -> bool:
    return (source_type, relation, target_type) in ALLOWED_SEMANTIC_EDGES
