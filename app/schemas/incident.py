from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.common import Priority, RawLogRef, Severity


class Remediation(BaseModel):
    title: str
    steps: list[str] = Field(default_factory=list)
    rationale: str
    operator_summary: str | None = None
    source: str = "rule"


class IncidentRecord(BaseModel):
    incident_id: str
    run_id: str
    timestamp: str
    first_seen: str | None = None
    last_seen: str | None = None
    service: str = "unknown"
    environment: str = "unknown"
    host: str = "unknown"
    container: str = "unknown"
    category: str
    summary: str
    severity: Severity
    priority: Priority
    confidence: float
    raw_log_refs: list[RawLogRef] = Field(default_factory=list)
    trace_id: str | None = None
    correlation_id: str | None = None
    correlation_group: str | None = None
    dedup_key: str
    count: int = 1
    remediation: Remediation | None = None
    slack_status: str = "pending"
    jira_status: str = "not_created"
    source_type: str = "plain"
    status_code: int | None = None
    level: str | None = None
    path: str | None = None
    method: str | None = None
    sample_messages: list[str] = Field(default_factory=list)
    related_services: list[str] = Field(default_factory=list)
    related_incident_ids: list[str] = Field(default_factory=list)
