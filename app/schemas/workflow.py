from __future__ import annotations

from pydantic import BaseModel, Field


class WorkflowMermaidResponse(BaseModel):
    title: str
    mermaid: str
    render_hint: str = "Render this string with Mermaid using flowchart LR or TD support."
    config_snapshot: dict[str, bool | str] = Field(default_factory=dict)
