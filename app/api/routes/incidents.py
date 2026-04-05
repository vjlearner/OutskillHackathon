from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlmodel import Session

from app.db.repositories.incident_repo import IncidentRepository
from app.db.repositories.run_repo import RunRepository
from app.db.session import get_session
from app.schemas.incident import IncidentRecord

router = APIRouter(prefix="/api/v1", tags=["incidents"])


@router.get("/runs/{run_id}/incidents", response_model=list[IncidentRecord])
def get_incidents(
    run_id: str,
    response: Response,
    severity: str | None = Query(default=None),
    service: str | None = Query(default=None),
    category: str | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=500),
    session: Session = Depends(get_session),
) -> list[IncidentRecord]:
    run = RunRepository(session).get_by_run_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")
    incidents = IncidentRepository(session).list_for_run(run_id)
    if severity:
        incidents = [i for i in incidents if i.severity == severity]
    if service:
        incidents = [i for i in incidents if i.service == service]
    if category:
        incidents = [i for i in incidents if i.category == category]
    response.headers["X-Total-Count"] = str(len(incidents))
    return incidents[offset: offset + limit]
