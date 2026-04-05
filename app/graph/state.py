from __future__ import annotations

from typing import Any, TypedDict

from app.schemas.incident import IncidentRecord
from app.schemas.timeline import RootCauseSummary, TimelineEntry


class WorkflowState(TypedDict, total=False):
    run_id: str
    filename: str
    raw_content: str
    lines: list[str]
    parsed_events: list[dict[str, Any]]
    incidents: list[IncidentRecord]
    cookbook_markdown: str
    slack_status: str
    jira_status: str
    jira_candidates: list[IncidentRecord]
    critical_count: int
    grouped_count: int
    node_trace: list[str]
    timeline: list[TimelineEntry]
    root_cause: RootCauseSummary
    correlation_groups: int
    errors: list[str]
