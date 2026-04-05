from fastapi import APIRouter

from app.core.config import settings
from app.schemas.run import ConfigStatusResponse

router = APIRouter(tags=["config"])


@router.get("/config/status", response_model=ConfigStatusResponse)
def config_status() -> ConfigStatusResponse:
    return ConfigStatusResponse(
        llm={
            "enabled": settings.llm.enabled,
            "provider": settings.llm.provider,
            "model": settings.llm.model,
            "configured": bool(settings.llm.api_key) or settings.llm.mock_mode,
            "mock_mode": settings.llm.mock_mode,
        },
        slack={
            "enabled": settings.integrations.slack.enabled,
            "configured": bool(settings.integrations.slack.webhook_url or settings.integrations.slack.bot_token),
            "test_mode": settings.integrations.slack.test_mode,
            "mode": settings.integrations.slack.mode,
        },
        jira={
            "enabled": settings.integrations.jira.enabled,
            "configured": bool(settings.integrations.jira.base_url and settings.integrations.jira.email and settings.integrations.jira.api_token),
            "test_mode": settings.integrations.jira.test_mode,
            "project_key": settings.integrations.jira.project_key,
        },
        security={
            "enabled": settings.security.enabled,
            "header_name": settings.security.header_name,
            "configured": bool(settings.security.api_key),
        },
    )
