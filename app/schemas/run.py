from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.incident import IncidentRecord
from app.schemas.timeline import RootCauseSummary, TimelineEntry


class RunSummary(BaseModel):
    total_incidents: int = 0
    critical_incidents: int = 0
    grouped_incidents: int = 0


class IntegrationSummary(BaseModel):
    slack_enabled: bool = False
    slack_status: str = "skipped"
    jira_enabled: bool = False
    jira_status: str = "skipped"


class RunResponse(BaseModel):
    run_id: str
    status: str
    summary: RunSummary
    integrations: IntegrationSummary
    cookbook_generated: bool = False
    incidents: list[IncidentRecord] = Field(default_factory=list)
    timeline: list[TimelineEntry] = Field(default_factory=list)
    root_cause: RootCauseSummary = Field(default_factory=RootCauseSummary)
    cookbook_markdown: str = ""
    node_trace: list[str] = Field(default_factory=list)


class ConfigStatusResponse(BaseModel):
    llm: dict
    slack: dict
    jira: dict
    security: dict
