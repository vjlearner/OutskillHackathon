from __future__ import annotations

from pydantic import BaseModel, Field


class ArtifactInfo(BaseModel):
    artifact_type: str
    content_type: str
    size_bytes: int = 0


class ArtifactListResponse(BaseModel):
    run_id: str
    artifacts: list[ArtifactInfo] = Field(default_factory=list)
