from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.core.config import settings
from app.graph.workflow import AnalysisWorkflow
from app.schemas.workflow import WorkflowMermaidResponse

router = APIRouter(prefix="/api/v1/workflow", tags=["workflow"])
workflow = AnalysisWorkflow()


@router.get("/mermaid", response_model=WorkflowMermaidResponse)
def get_workflow_mermaid() -> WorkflowMermaidResponse:
    return WorkflowMermaidResponse(
        title="Incident Analysis Workflow",
        mermaid=workflow.get_mermaid_diagram(),
        config_snapshot={
            "slack_enabled": settings.integrations.slack.enabled,
            "jira_enabled": settings.integrations.jira.enabled,
            "llm_enabled": settings.llm.enabled,
            "llm_mode": "mock" if settings.llm.mock_mode else settings.llm.model,
        },
    )


@router.get("/mermaid/view", response_class=HTMLResponse)
def view_workflow_mermaid() -> HTMLResponse:
    mermaid = workflow.get_mermaid_diagram()
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Incident Analysis Workflow</title>
  <script type="module">
    import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
    mermaid.initialize({{ startOnLoad: true, theme: 'default' }});
  </script>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 2rem; }}
    .container {{ max-width: 1200px; margin: 0 auto; }}
    pre {{ background: #f5f5f5; padding: 1rem; border-radius: 8px; overflow-x: auto; }}
    .note {{ color: #555; margin-bottom: 1rem; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Incident Analysis Workflow</h1>
    <p class="note">This is the live Mermaid view of the backend LangGraph workflow.</p>
    <pre class="mermaid">{mermaid}</pre>
  </div>
</body>
</html>
"""
    return HTMLResponse(content=html)
