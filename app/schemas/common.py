from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

Severity = Literal["critical", "high", "medium", "low"]
Priority = Literal["P1", "P2", "P3", "P4"]
Status = Literal["pending", "completed", "failed", "skipped", "config_missing", "mock_sent", "mock_created", "sent", "created", "not_created"]


class RawLogRef(BaseModel):
    file: str
    line_start: int
    line_end: int


class HealthResponse(BaseModel):
    status: str = "ok"
