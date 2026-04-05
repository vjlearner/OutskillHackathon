from __future__ import annotations

import httpx

from app.core.config import settings
from app.core.exceptions import IntegrationConfigError
from app.schemas.incident import IncidentRecord


class SlackService:
    def send_summary(self, run_id: str, incidents: list[IncidentRecord]) -> str:
        cfg = settings.integrations.slack
        if not cfg.enabled:
            return "skipped"
        if cfg.test_mode:
            return "mock_sent"
        if cfg.mode == "webhook":
            if not cfg.webhook_url:
                raise IntegrationConfigError("Slack is enabled but webhook_url is missing.")
            payload = {"text": self._format_summary(run_id, incidents)}
            with httpx.Client(timeout=20) as client:
                client.post(cfg.webhook_url, json=payload).raise_for_status()
            return "sent"
        if cfg.mode == "api":
            if not cfg.bot_token:
                raise IntegrationConfigError("Slack API mode requires bot_token.")
            payload = {
                "channel": cfg.default_channel,
                "text": self._format_summary(run_id, incidents),
                "mrkdwn": True,
            }
            with httpx.Client(timeout=20, headers={"Authorization": f"Bearer {cfg.bot_token}"}) as client:
                response = client.post("https://slack.com/api/chat.postMessage", json=payload)
                response.raise_for_status()
                body = response.json()
                if not body.get("ok"):
                    raise IntegrationConfigError(f"Slack API error: {body.get('error', 'unknown_error')}")
            return "sent"
        raise IntegrationConfigError("Unsupported Slack mode. Use webhook or api.")

    def _format_summary(self, run_id: str, incidents: list[IncidentRecord]) -> str:
        total = len(incidents)
        critical = sum(1 for item in incidents if item.severity == "critical")
        correlation_groups = len({item.correlation_group for item in incidents if item.correlation_group})
        lines = [
            f"*Incident analysis completed* for `{run_id}`",
            f"• Total incidents: *{total}*",
            f"• Critical incidents: *{critical}*",
            f"• Correlation groups: *{correlation_groups}*",
        ]
        for incident in incidents[:5]:
            related = f", related={','.join(incident.related_services[:3])}" if incident.related_services else ""
            lines.append(
                f"• `{incident.severity.upper()}` {incident.service} - {incident.category} (count={incident.count}, confidence={incident.confidence:.2f}{related})"
            )
        return "\n".join(lines)
