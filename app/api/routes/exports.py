from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlmodel import Session

from app.db.repositories.artifact_repo import ArtifactRepository
from app.db.repositories.incident_repo import IncidentRepository
from app.db.repositories.run_repo import RunRepository
from app.db.session import get_session
from app.schemas.artifact import ArtifactInfo, ArtifactListResponse
from app.schemas.run import IntegrationSummary, RunResponse, RunSummary
from app.services.export_service import ExportService
from app.services.root_cause.root_cause_service import RootCauseService
from app.services.timeline.timeline_service import TimelineService
from app.core.config import settings

router = APIRouter(prefix="/api/v1", tags=["exports"])
export_service = ExportService()
timeline_service = TimelineService()
root_cause_service = RootCauseService()


def _build_run_response(run, incidents, timeline, root_cause) -> RunResponse:
    return RunResponse(
        run_id=run.run_id,
        status=run.status,
        summary=RunSummary(
            total_incidents=len(incidents),
            critical_incidents=sum(1 for i in incidents if i.severity == "critical"),
            grouped_incidents=sum(1 for i in incidents if i.count > 1),
        ),
        integrations=IntegrationSummary(
            slack_enabled=settings.integrations.slack.enabled,
            slack_status=run.slack_status,
            jira_enabled=settings.integrations.jira.enabled,
            jira_status=run.jira_status,
        ),
        cookbook_generated=bool(run.cookbook_markdown),
        incidents=incidents,
        timeline=timeline,
        root_cause=root_cause,
        cookbook_markdown=run.cookbook_markdown,
        node_trace=json.loads(run.node_trace_json or "[]"),
    )


@router.get("/runs/{run_id}/artifacts", response_model=ArtifactListResponse)
def list_artifacts(run_id: str, session: Session = Depends(get_session)) -> ArtifactListResponse:
    run = RunRepository(session).get_by_run_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")
    rows = ArtifactRepository(session).list_for_run(run_id)
    return ArtifactListResponse(
        run_id=run_id,
        artifacts=[
            ArtifactInfo(artifact_type=row.artifact_type, content_type=row.content_type, size_bytes=len(row.payload.encode("utf-8")))
            for row in rows
        ],
    )


@router.get("/runs/{run_id}/export/json")
def export_run_json(run_id: str, session: Session = Depends(get_session)) -> dict:
    run = RunRepository(session).get_by_run_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")
    artifact_repo = ArtifactRepository(session)
    artifact = artifact_repo.get(run_id, "run_export_json")
    if artifact:
        return json.loads(artifact.payload)
    incidents = IncidentRepository(session).list_for_run(run_id)
    timeline = timeline_service.build(incidents)
    root_cause = root_cause_service.summarize(incidents)
    run_response = _build_run_response(run, incidents, timeline, root_cause)
    payload = export_service.build_run_export(run_response)
    artifact_repo.upsert(run_id, "run_export_json", export_service.dumps_json(payload))
    return payload


@router.get("/runs/{run_id}/export/markdown", response_class=PlainTextResponse)
def export_run_markdown(run_id: str, session: Session = Depends(get_session)) -> str:
    run = RunRepository(session).get_by_run_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")
    artifact_repo = ArtifactRepository(session)
    artifact = artifact_repo.get(run_id, "run_export_markdown")
    if artifact:
        return artifact.payload
    incidents = IncidentRepository(session).list_for_run(run_id)
    timeline = timeline_service.build(incidents)
    root_cause = root_cause_service.summarize(incidents)
    markdown = export_service.build_markdown_export(
        run_id=run_id,
        incidents=incidents,
        timeline=timeline,
        root_cause=root_cause,
        cookbook_markdown=run.cookbook_markdown,
    )
    artifact_repo.upsert(run_id, "run_export_markdown", markdown, content_type="text/markdown")
    return markdown
