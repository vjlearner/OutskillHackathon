from __future__ import annotations

from app.schemas.incident import IncidentRecord
from app.services.llm.openrouter_provider import OpenRouterProvider


class CookbookService:
    def __init__(self) -> None:
        self.provider = OpenRouterProvider()

    def build(self, run_id: str, incidents: list[IncidentRecord]) -> str:
        if self.provider.is_available() and incidents:
            enhanced = self._build_with_llm(run_id, incidents)
            if enhanced:
                return enhanced
        return self._build_rule_based(run_id, incidents)

    def _build_rule_based(self, run_id: str, incidents: list[IncidentRecord]) -> str:
        lines = [f"# Cookbook for {run_id}", "", "## Incident checklist"]
        for incident in incidents:
            lines.append(f"### {incident.service} - {incident.category}")
            lines.append(f"- Severity: {incident.severity}")
            lines.append(f"- Priority: {incident.priority}")
            lines.append(f"- Count: {incident.count}")
            if incident.remediation:
                lines.append(f"- Action: {incident.remediation.title}")
                if incident.remediation.operator_summary:
                    lines.append(f"- Operator summary: {incident.remediation.operator_summary}")
                for step in incident.remediation.steps:
                    lines.append(f"  - {step}")
            lines.append("")
        return "\n".join(lines)

    def _build_with_llm(self, run_id: str, incidents: list[IncidentRecord]) -> str:
        incident_summary = [
            {
                "service": incident.service,
                "category": incident.category,
                "severity": incident.severity,
                "priority": incident.priority,
                "count": incident.count,
                "remediation": incident.remediation.model_dump() if incident.remediation else None,
            }
            for incident in incidents[:8]
        ]
        system_prompt = (
            "You are an SRE incident manager. Produce concise markdown only. "
            "Create a practical cookbook grouped by stabilization order, verification, and rollback/follow-up."
        )
        user_prompt = (
            f"Build a cookbook for run {run_id}. Include ordered checklists and mention the highest severity items first.\n"
            f"cookbook input: {incident_summary}"
        )
        text = self.provider.generate_text(system_prompt, user_prompt)
        return text.strip()
