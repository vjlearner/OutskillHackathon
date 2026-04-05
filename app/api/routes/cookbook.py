from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db.repositories.run_repo import RunRepository
from app.db.session import get_session
from app.schemas.cookbook import CookbookResponse

router = APIRouter(prefix="/api/v1", tags=["cookbook"])


@router.get("/runs/{run_id}/cookbook", response_model=CookbookResponse)
def get_cookbook(run_id: str, session: Session = Depends(get_session)) -> CookbookResponse:
    row = RunRepository(session).get_by_run_id(run_id)
    if not row:
        raise HTTPException(status_code=404, detail="Run not found.")
    return CookbookResponse(run_id=run_id, markdown=row.cookbook_markdown)
