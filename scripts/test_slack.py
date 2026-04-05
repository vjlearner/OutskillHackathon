from app.core.config import settings
from app.services.notifications.slack_service import SlackService

if __name__ == "__main__":
    print({"enabled": settings.integrations.slack.enabled, "status": SlackService().send_summary("test_run", [])})
