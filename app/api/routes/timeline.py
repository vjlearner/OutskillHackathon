from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

import json

from app.db.repositories.artifact_repo import ArtifactRepository
from app.db.repositories.incident_repo import IncidentRepository
from app.db.repositories.run_repo import RunRepository
from app.db.session import get_session
from app.schemas.timeline import RootCauseSummary, TimelineEntry
from app.services.root_cause.root_cause_service import RootCauseService
from app.services.timeline.timeline_service import TimelineService

router = APIRouter(prefix="/api/v1", tags=["timeline"])


@router.get("/runs/{run_id}/timeline", response_model=list[TimelineEntry])
def get_timeline(run_id: str, session: Session = Depends(get_session)) -> list[TimelineEntry]:
    run = RunRepository(session).get_by_run_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")
    artifact = ArtifactRepository(session).get(run_id, "timeline")
    if artifact:
        return [TimelineEntry(**item) for item in json.loads(artifact.payload)]
    incidents = IncidentRepository(session).list_for_run(run_id)
    return TimelineService().build(incidents)


@router.get("/runs/{run_id}/root-cause", response_model=RootCauseSummary)
def get_root_cause(run_id: str, session: Session = Depends(get_session)) -> RootCauseSummary:
    run = RunRepository(session).get_by_run_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")
    artifact = ArtifactRepository(session).get(run_id, "root_cause")
    if artifact:
        return RootCauseSummary(**json.loads(artifact.payload))
    incidents = IncidentRepository(session).list_for_run(run_id)
    return RootCauseService().summarize(incidents)
