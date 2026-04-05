from __future__ import annotations

import json

from app.schemas.incident import IncidentRecord, Remediation
from app.services.llm.openrouter_provider import OpenRouterProvider


PLAYBOOKS = {
    "database_timeout": Remediation(
        title="Check DB connection pool saturation",
        steps=[
            "Inspect database latency, connection pool usage, and slow queries.",
            "Scale the database or application pool if saturation is sustained.",
            "Restart unhealthy application pods only after confirming root cause.",
        ],
        rationale="The log pattern matches repeated database connectivity or pool exhaustion behavior.",
        operator_summary="Verify pool saturation before restarting any stateful dependency.",
    ),
    "authentication_failure": Remediation(
        title="Validate auth tokens and identity provider connectivity",
        steps=[
            "Verify token issuer, expiry, and signing configuration.",
            "Check recent auth service changes and upstream identity provider health.",
            "Review rate limits or clock skew on affected nodes.",
        ],
        rationale="The pattern indicates repeated authorization or token validation failures.",
        operator_summary="Focus first on token validity and IdP health before recycling auth pods.",
    ),
    "resource_exhaustion": Remediation(
        title="Stabilize resource pressure",
        steps=[
            "Check memory, CPU, and ephemeral storage usage on impacted workloads.",
            "Increase requests and limits or reduce traffic if safe.",
            "Inspect recent deploys for memory leaks or concurrency spikes.",
        ],
        rationale="The event sequence indicates the workload is exceeding available runtime resources.",
        operator_summary="Contain the blast radius by reducing pressure before changing deployment shape.",
    ),
    "dependency_unavailable": Remediation(
        title="Restore downstream dependency availability",
        steps=[
            "Check the health of the dependency and network path.",
            "Review timeout, retry, and circuit breaker settings.",
            "Fail over or degrade gracefully if the dependency remains unavailable.",
        ],
        rationale="The logs indicate requests are failing because an upstream or downstream dependency is unreachable.",
        operator_summary="Confirm dependency health and network reachability before pushing a retry-heavy fix.",
    ),
    "deployment_config_issue": Remediation(
        title="Correct deployment or configuration issue",
        steps=[
            "Inspect the latest deployment manifest and environment variables.",
            "Verify image availability and secrets/configmaps mounting.",
            "Roll back the release if the current deployment is unstable.",
        ],
        rationale="The observed failure mode matches deployment-time configuration or image issues.",
        operator_summary="Compare the current release against the last known-good deployment before rolling forward again.",
    ),
    "general_anomaly": Remediation(
        title="Inspect anomalous errors",
        steps=["Review surrounding logs, metrics, and recent deploys to isolate the cause."],
        rationale="The line contains an error-like signal but does not match a specialized rule yet.",
        operator_summary="Collect correlated telemetry first, then refine the incident class if needed.",
    ),
}


class RemediationService:
    def __init__(self) -> None:
        self.provider = OpenRouterProvider()

    def apply(self, incidents: list[IncidentRecord]) -> list[IncidentRecord]:
        for incident in incidents:
            base = PLAYBOOKS.get(incident.category, PLAYBOOKS["general_anomaly"]).model_copy(deep=True)
            incident.remediation = base
            refined = self._refine_with_llm(incident)
            if refined:
                incident.remediation = refined
        return incidents

    def _refine_with_llm(self, incident: IncidentRecord) -> Remediation | None:
        if not self.provider.is_available():
            return None
        if incident.confidence < 0.7:
            return None
        system_prompt = (
            "You are an SRE remediation assistant. Return compact JSON only with keys: "
            "title, steps, rationale, operator_summary. Keep each step actionable."
        )
        user_prompt = json.dumps(
            {
                "instruction": "Return JSON only. Refine the remediation for this incident.",
                "incident": {
                    "service": incident.service,
                    "category": incident.category,
                    "severity": incident.severity,
                    "summary": incident.summary,
                    "count": incident.count,
                },
                "existing_remediation": incident.remediation.model_dump() if incident.remediation else {},
            }
        )
        data = self.provider.generate_json(system_prompt, user_prompt)
        if not data:
            return None
        title = data.get("title") or (incident.remediation.title if incident.remediation else "Investigate incident")
        steps = data.get("steps") if isinstance(data.get("steps"), list) else (incident.remediation.steps if incident.remediation else [])
        rationale = data.get("rationale") or (incident.remediation.rationale if incident.remediation else incident.summary)
        operator_summary = data.get("operator_summary") or (incident.remediation.operator_summary if incident.remediation else None)
        return Remediation(
            title=str(title),
            steps=[str(step) for step in steps],
            rationale=str(rationale),
            operator_summary=str(operator_summary) if operator_summary else None,
            source="llm",
        )
