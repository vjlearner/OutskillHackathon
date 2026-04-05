from __future__ import annotations

from pydantic import BaseModel, Field


class TimelineEntry(BaseModel):
    timestamp: str
    service: str
    category: str
    severity: str
    summary: str
    correlation_group: str | None = None
    related_services: list[str] = Field(default_factory=list)


class RootCauseSummary(BaseModel):
    probable_category: str = "unknown"
    severity: str = "low"
    confidence: float = 0.0
    summary: str = ""
    impacted_services: list[str] = Field(default_factory=list)
    supporting_incident_ids: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
