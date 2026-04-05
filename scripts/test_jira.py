from app.core.config import settings
from app.services.ticketing.jira_service import JiraService

if __name__ == "__main__":
    print({"enabled": settings.integrations.jira.enabled, "status": JiraService().create_tickets([])})
