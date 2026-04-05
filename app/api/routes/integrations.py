from fastapi import APIRouter, HTTPException

from app.core.exceptions import IntegrationConfigError
from app.services.llm.openrouter_provider import OpenRouterProvider
from app.services.notifications.slack_service import SlackService
from app.services.ticketing.jira_service import JiraService

router = APIRouter(prefix="/api/v1/integrations", tags=["integrations"])


@router.post("/slack/test")
def slack_test() -> dict:
    try:
        status = SlackService().send_summary("test_run", [])
        return {"status": status}
    except IntegrationConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/jira/test")
def jira_test() -> dict:
    try:
        status = JiraService().create_tickets([])
        return {"status": status}
    except IntegrationConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/llm/test")
def llm_test() -> dict:
    provider = OpenRouterProvider()
    text = provider.generate_text("You are a test assistant.", "Reply with connectivity ok.")
    return {"status": "ok", "response": text}
