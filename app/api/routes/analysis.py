from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from sqlmodel import Session

from app.core.config import settings
from app.db.models import Run
from app.db.repositories.artifact_repo import ArtifactRepository
from app.db.repositories.incident_repo import IncidentRepository
from app.db.repositories.run_repo import RunRepository
from app.db.session import get_session
from app.graph.workflow import AnalysisWorkflow
from app.schemas.run import IntegrationSummary, RunResponse, RunSummary
from app.services.export_service import ExportService
from app.services.root_cause.root_cause_service import RootCauseService
from app.services.timeline.timeline_service import TimelineService
from app.services.ingestion.reader import LogReader

router = APIRouter(prefix="/api/v1", tags=["analysis"])
reader = LogReader()
workflow = AnalysisWorkflow()
timeline_service = TimelineService()
root_cause_service = RootCauseService()
export_service = ExportService()


def _build_response(run: Run, incidents, grouped_count: int | None = None, timeline=None, root_cause=None) -> RunResponse:
    timeline = timeline if timeline is not None else timeline_service.build(incidents)
    root_cause = root_cause if root_cause is not None else root_cause_service.summarize(incidents)
    return RunResponse(
        run_id=run.run_id,
        status=run.status,
        summary=RunSummary(
            total_incidents=len(incidents),
            critical_incidents=sum(1 for i in incidents if i.severity == "critical"),
            grouped_incidents=grouped_count if grouped_count is not None else sum(1 for i in incidents if i.count > 1),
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


def _persist_artifacts(run_id: str, response: RunResponse, artifact_repo: ArtifactRepository) -> None:
    artifact_repo.upsert(run_id, "timeline", json.dumps([item.model_dump(mode="json") for item in response.timeline], indent=2))
    artifact_repo.upsert(run_id, "root_cause", json.dumps(response.root_cause.model_dump(mode="json"), indent=2))
    artifact_repo.upsert(run_id, "cookbook_markdown", response.cookbook_markdown, content_type="text/markdown")
    artifact_repo.upsert(run_id, "run_export_json", export_service.dumps_json(export_service.build_run_export(response)))
    artifact_repo.upsert(
        run_id,
        "run_export_markdown",
        export_service.build_markdown_export(run_id, response.incidents, response.timeline, response.root_cause, response.cookbook_markdown),
        content_type="text/markdown",
    )


@router.post("/runs/upload", response_model=RunResponse)
async def upload_run(file: UploadFile = File(...), session: Session = Depends(get_session)) -> RunResponse:
    contents = await file.read()
    if len(contents) > settings.analysis.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Upload exceeds configured size limit.")
    loaded = reader.load_upload(file.filename or "uploaded.log", contents)
    run_id = f"run_{uuid4().hex[:10]}"
    repo = RunRepository(session)
    row = repo.create(Run(run_id=run_id, filename=loaded.filename, raw_content=loaded.content))
    return _build_response(row, [], grouped_count=0)


@router.post("/runs/{run_id}/analyze", response_model=RunResponse)
def analyze_run(run_id: str, session: Session = Depends(get_session)) -> RunResponse:
    run_repo = RunRepository(session)
    incident_repo = IncidentRepository(session)
    artifact_repo = ArtifactRepository(session)
    row = run_repo.get_by_run_id(run_id)
    if not row:
        raise HTTPException(status_code=404, detail="Run not found.")
    result = workflow.run(run_id=run_id, filename=row.filename, lines=row.raw_content.splitlines())
    row.status = "completed"
    row.cookbook_markdown = result["cookbook_markdown"]
    row.slack_status = result["slack_status"]
    row.jira_status = result["jira_status"]
    row.node_trace_json = json.dumps(result.get("node_trace", []))
    row = run_repo.save(row)
    incident_repo.replace_for_run(run_id, result["incidents"])
    response = _build_response(
        row,
        result["incidents"],
        grouped_count=result.get("grouped_count"),
        timeline=result.get("timeline"),
        root_cause=result.get("root_cause"),
    )
    _persist_artifacts(run_id, response, artifact_repo)
    return response


@router.post("/demo/analyze-sample", response_model=RunResponse)
def analyze_sample(sample_name: str = "sample_k8s.log", session: Session = Depends(get_session)) -> RunResponse:
    fixtures_dir = Path(__file__).resolve().parents[3] / "tests" / "fixtures"
    sample_path = fixtures_dir / sample_name
    if not sample_path.exists():
        raise HTTPException(status_code=404, detail="Sample log not found.")
    loaded = reader.load_file(str(sample_path))
    run_id = f"run_{uuid4().hex[:10]}"
    run_repo = RunRepository(session)
    incident_repo = IncidentRepository(session)
    artifact_repo = ArtifactRepository(session)
    row = run_repo.create(Run(run_id=run_id, filename=loaded.filename, raw_content=loaded.content, status="pending"))
    result = workflow.run(run_id=run_id, filename=loaded.filename, lines=loaded.lines)
    row.status = "completed"
    row.cookbook_markdown = result["cookbook_markdown"]
    row.slack_status = result["slack_status"]
    row.jira_status = result["jira_status"]
    row.node_trace_json = json.dumps(result.get("node_trace", []))
    row = run_repo.save(row)
    incident_repo.replace_for_run(run_id, result["incidents"])
    response = _build_response(
        row,
        result["incidents"],
        grouped_count=result.get("grouped_count"),
        timeline=result.get("timeline"),
        root_cause=result.get("root_cause"),
    )
    _persist_artifacts(run_id, response, artifact_repo)
    return response


@router.get("/runs", response_model=list[RunResponse])
def list_runs(
    response: Response,
    status: str | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=500),
    session: Session = Depends(get_session),
) -> list[RunResponse]:
    run_repo = RunRepository(session)
    incident_repo = IncidentRepository(session)
    responses: list[RunResponse] = []
    runs = run_repo.list_all()
    if status:
        runs = [run for run in runs if run.status == status]
    response.headers["X-Total-Count"] = str(len(runs))
    for run in runs[offset: offset + limit]:
        incidents = incident_repo.list_for_run(run.run_id)
        responses.append(_build_response(run, incidents))
    return responses


@router.get("/runs/{run_id}", response_model=RunResponse)
def get_run(run_id: str, session: Session = Depends(get_session)) -> RunResponse:
    run_repo = RunRepository(session)
    incident_repo = IncidentRepository(session)
    row = run_repo.get_by_run_id(run_id)
    if not row:
        raise HTTPException(status_code=404, detail="Run not found.")
    incidents = incident_repo.list_for_run(run_id)
    return _build_response(row, incidents)
