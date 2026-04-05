from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.api.routes.analysis import router as analysis_router
from app.api.routes.config_status import router as config_router
from app.api.routes.cookbook import router as cookbook_router
from app.api.routes.exports import router as exports_router
from app.api.routes.health import router as health_router
from app.api.routes.incidents import router as incidents_router
from app.api.routes.integrations import router as integrations_router
from app.api.routes.timeline import router as timeline_router
from app.api.routes.workflow import router as workflow_router
from app.core.logging import configure_logging
from app.core.security import require_api_key
from app.db.session import init_db

configure_logging()
init_db()

app = FastAPI(title="Incident Analysis Backend", version="0.1.0", dependencies=[Depends(require_api_key)])


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": {"code": exc.status_code, "message": exc.detail, "path": str(request.url.path)}})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"error": {"code": 500, "message": str(exc), "path": str(request.url.path)}})
app.include_router(health_router)
app.include_router(config_router)
app.include_router(analysis_router)
app.include_router(incidents_router)
app.include_router(cookbook_router)
app.include_router(exports_router)
app.include_router(integrations_router)
app.include_router(workflow_router)
app.include_router(timeline_router)
