from __future__ import annotations

import httpx

from app.core.config import settings
from app.core.exceptions import IntegrationConfigError
from app.schemas.incident import IncidentRecord


class JiraService:
    def create_tickets(self, incidents: list[IncidentRecord]) -> str:
        cfg = settings.integrations.jira
        if not cfg.enabled:
            return "skipped"
        if cfg.test_mode:
            return "mock_created"
        if not (cfg.base_url and cfg.email and cfg.api_token):
            raise IntegrationConfigError("Jira is enabled but base_url/email/api_token is incomplete.")
        if not incidents:
            return "skipped"
        payload = self._build_payload(incidents)
        with httpx.Client(timeout=20, auth=(cfg.email, cfg.api_token)) as client:
            client.post(f"{cfg.base_url.rstrip('/')}/rest/api/3/issue", json=payload).raise_for_status()
        return "created"

    def _build_payload(self, incidents: list[IncidentRecord]) -> dict:
        cfg = settings.integrations.jira
        first = incidents[0]
        description_lines = [
            f"Detected {len(incidents)} Jira candidate incident(s).",
            "",
            "Incident summary:",
        ]
        for incident in incidents:
            correlation = f" / corr={incident.correlation_group}" if incident.correlation_group else ""
            description_lines.append(
                f"- [{incident.severity.upper()}] {incident.service} / {incident.category} / confidence={incident.confidence:.2f} / count={incident.count}{correlation}"
            )
            if incident.related_services:
                description_lines.append(f"  Related services: {', '.join(incident.related_services)}")
            if incident.remediation:
                description_lines.append(f"  Remediation: {incident.remediation.title}")
                description_lines.append(f"  Why: {incident.remediation.rationale}")
        description_text = "\n".join(description_lines)
        return {
            "fields": {
                "project": {"key": cfg.project_key},
                "summary": f"[{first.severity.upper()}] {first.service} - {first.category}",
                "issuetype": {"name": cfg.issue_type},
                "labels": ["incident-analysis", first.category, first.service.replace("_", "-")],
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [{"type": "text", "text": description_text}],
                        }
                    ],
                },
            }
        }
