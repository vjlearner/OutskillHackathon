from __future__ import annotations

import json
from typing import Any

from app.schemas.incident import IncidentRecord
from app.schemas.run import RunResponse
from app.schemas.timeline import RootCauseSummary, TimelineEntry


class ExportService:
    def build_run_export(
        self,
        run_response: RunResponse,
    ) -> dict[str, Any]:
        return run_response.model_dump(mode="json")

    def build_markdown_export(
        self,
        run_id: str,
        incidents: list[IncidentRecord],
        timeline: list[TimelineEntry],
        root_cause: RootCauseSummary,
        cookbook_markdown: str,
    ) -> str:
        lines: list[str] = []
        lines.append(f"# Incident Analysis Report: {run_id}")
        lines.append("")
        lines.append("## Root Cause")
        lines.append(f"- Category: {root_cause.probable_category}")
        lines.append(f"- Severity: {root_cause.severity}")
        lines.append(f"- Confidence: {root_cause.confidence}")
        lines.append(f"- Summary: {root_cause.summary}")
        if root_cause.impacted_services:
            lines.append(f"- Impacted Services: {', '.join(root_cause.impacted_services)}")
        lines.append("")
        lines.append("## Timeline")
        if timeline:
            for entry in timeline:
                lines.append(
                    f"- {entry.timestamp} | {entry.service} | {entry.severity} | {entry.category} | {entry.summary}"
                )
        else:
            lines.append("- No timeline entries available")
        lines.append("")
        lines.append("## Incidents")
        if incidents:
            for incident in incidents:
                lines.append(
                    f"### {incident.incident_id}: {incident.summary}\n"
                    f"- Service: {incident.service}\n"
                    f"- Category: {incident.category}\n"
                    f"- Severity: {incident.severity}\n"
                    f"- Priority: {incident.priority}\n"
                    f"- Confidence: {incident.confidence}\n"
                    f"- Count: {incident.count}"
                )
                if incident.sample_messages:
                    lines.append(f"- Sample: {incident.sample_messages[0]}")
                lines.append("")
        else:
            lines.append("- No incidents found")
        lines.append("## Cookbook")
        lines.append(cookbook_markdown or "No cookbook generated")
        return "\n".join(lines).strip() + "\n"

    @staticmethod
    def dumps_json(payload: dict[str, Any]) -> str:
        return json.dumps(payload, indent=2)
