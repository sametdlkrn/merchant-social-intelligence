"""
Normalized store model.

This is the single structure the rest of the pipeline (graph builder,
pattern engine, scoring, insights, content) operates on. It is built by
app/utils/normalization.py from RawStoreBundle and is intentionally a much
flatter, cleaner shape than the raw API payloads.
"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class NormalizedRadar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: Optional[str] = None
    country: Optional[str] = None
    category: Optional[str] = None
    product_count: Optional[int] = None
    theme: Optional[str] = None
    apps: list[str] = Field(default_factory=list)
    currency: Optional[str] = None
    has_email: bool = False
    social_platforms: list[str] = Field(default_factory=list)
    ads_active: bool = False
    ads_count: Optional[int] = None
    shopify_verified: Optional[bool] = None
    product_verified: Optional[bool] = None


class NormalizedDoctorSignal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    group: str  # policy_trust | contact_conversion | product_page | technical_ux
    present: Optional[bool] = None
    value: Optional[Any] = None


class NormalizedDoctor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    signals: list[NormalizedDoctorSignal] = Field(default_factory=list)

    def get(self, name: str) -> Optional[NormalizedDoctorSignal]:
        for s in self.signals:
            if s.name == name:
                return s
        return None

    def group(self, group: str) -> list[NormalizedDoctorSignal]:
        return [s for s in self.signals if s.group == group]


class NormalizedBlueprint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    blueprint_available: bool = False
    # The real, single-sentence Blueprint diagnostic (e.g. "Weak trust
    # layer"), when Blueprint has one. Graph Story generation must use this
    # verbatim value — never a placeholder like "Blueprint Insight Available".
    insight: Optional[str] = None
    recommendations: list[dict[str, Any]] = Field(default_factory=list)


class GraphSummary(BaseModel):
    """Lightweight summary of this store's slice of the graph (populated later)."""

    model_config = ConfigDict(extra="forbid")

    node_count: int = 0
    edge_count: int = 0
    node_types: list[str] = Field(default_factory=list)


class NormalizedStore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    store_id: str
    domain: str
    radar: NormalizedRadar = Field(default_factory=NormalizedRadar)
    doctor: NormalizedDoctor = Field(default_factory=NormalizedDoctor)
    blueprint: NormalizedBlueprint = Field(default_factory=NormalizedBlueprint)
    data_completeness_score: float = 0.0
    graph: GraphSummary = Field(default_factory=GraphSummary)
    social_score: float = 0.0
