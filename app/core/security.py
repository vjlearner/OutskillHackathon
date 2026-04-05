from __future__ import annotations

from fastapi import Header, HTTPException

from app.core.config import settings


async def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if not settings.security.enabled:
        return
    if not settings.security.api_key:
        raise HTTPException(status_code=503, detail="Authentication is enabled but no API key is configured.")
    if x_api_key != settings.security.api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")
