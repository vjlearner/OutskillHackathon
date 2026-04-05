from __future__ import annotations

from typing import Optional

from sqlmodel import Field, SQLModel


class Run(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    run_id: str = Field(index=True, unique=True)
    filename: str
    status: str = "pending"
    raw_content: str
    cookbook_markdown: str = ""
    slack_status: str = "skipped"
    jira_status: str = "skipped"
    node_trace_json: str = "[]"


class Incident(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    incident_id: str = Field(index=True, unique=True)
    run_id: str = Field(index=True)
    payload_json: str


class Artifact(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    run_id: str = Field(index=True)
    artifact_type: str = Field(index=True)
    content_type: str = "application/json"
    payload: str = ""
