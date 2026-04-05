from __future__ import annotations

from pydantic import BaseModel, Field


class PaginationMeta(BaseModel):
    offset: int = 0
    limit: int = 50
    total: int = 0


class ErrorEnvelope(BaseModel):
    error: dict = Field(default_factory=dict)
