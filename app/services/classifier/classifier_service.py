from __future__ import annotations

import re

from app.schemas.common import RawLogRef
from app.schemas.incident import IncidentRecord
from app.services.parser.parser_service import ParsedEvent


CATEGORY_RULES = [
    {
        "category": "database_timeout",
        "needles": ["db timeout", "database timeout", "connection pool exhausted", "could not obtain connection"],
        "severity": "high",
        "priority": "P1",
    },
    {
        "category": "authentication_failure",
        "needles": ["auth failed", "invalid token", "unauthorized", "forbidden", "login failed", "jwt expired"],
        "severity": "high",
        "priority": "P1",
    },
    {
        "category": "resource_exhaustion",
        "needles": ["oomkilled", "out of memory", "cpu throttling", "disk full", "memory pressure"],
        "severity": "critical",
        "priority": "P1",
    },
    {
        "category": "dependency_unavailable",
        "needles": ["503", "connection refused", "upstream unavailable", "bad gateway", "service unavailable"],
        "severity": "high",
        "priority": "P1",
    },
    {
        "category": "deployment_config_issue",
        "needles": ["crashloopbackoff", "imagepullbackoff", "config error", "misconfigured", "failed liveness probe"],
        "severity": "medium",
        "priority": "P2",
    },
    {
        "category": "latency_spike",
        "needles": ["latency", "slow query", "response time", "timed out after"],
        "severity": "medium",
        "priority": "P2",
    },
]

ERROR_TOKENS = ["error", "warn", "warning", "exception", "failed", "fatal", "critical"]


class ClassifierService:
    def classify(self, run_id: str, filename: str, events: list[ParsedEvent]) -> list[IncidentRecord]:
        incidents: list[IncidentRecord] = []
        for event in events:
            classification = self._classify_event(event)
            if not classification:
                continue
            category, severity, priority, confidence = classification
            dedup_key = self._build_dedup_key(event=event, category=category)
            incidents.append(
                IncidentRecord(
                    incident_id=f"{run_id}-{event.line_no}",
                    run_id=run_id,
                    timestamp=event.timestamp,
                    first_seen=event.timestamp,
                    last_seen=event.timestamp,
                    service=event.service,
                    environment=event.environment,
                    host=event.host,
                    container=event.container,
                    category=category,
                    summary=self._build_summary(event, category),
                    severity=severity,  # type: ignore[arg-type]
                    priority=priority,  # type: ignore[arg-type]
                    confidence=confidence,
                    raw_log_refs=[RawLogRef(file=filename, line_start=event.line_no, line_end=event.line_no)],
                    trace_id=event.trace_id,
                    correlation_id=event.correlation_id,
                    dedup_key=dedup_key,
                    source_type=event.source_type,
                    status_code=event.status_code,
                    level=event.level,
                    path=event.path,
                    method=event.method,
                    sample_messages=[event.message[:240]],
                    related_services=[event.service] if event.service != "unknown" else [],
                )
            )
        return incidents

    def _classify_event(self, event: ParsedEvent) -> tuple[str, str, str, float] | None:
        message_lower = event.message.lower()
        for rule in CATEGORY_RULES:
            if any(needle in message_lower for needle in rule["needles"]):
                confidence = 0.9 if rule["severity"] in {"critical", "high"} else 0.78
                return rule["category"], rule["severity"], rule["priority"], confidence

        if event.status_code is not None:
            if event.status_code >= 500:
                return "dependency_unavailable", "high", "P1", 0.92
            if event.status_code in {401, 403}:
                return "authentication_failure", "high", "P1", 0.9
            if event.status_code == 429:
                return "resource_exhaustion", "high", "P1", 0.84

        if re.search(r"\b(crashloop|backoff|terminated|evicted)\b", message_lower):
            return "deployment_config_issue", "medium", "P2", 0.77

        if event.level and event.level.lower() in {"error", "critical", "fatal"}:
            return "general_anomaly", "medium", "P3", 0.7

        if not any(token in message_lower for token in ERROR_TOKENS):
            return None
        return "general_anomaly", "low", "P4", 0.58

    @staticmethod
    def _build_dedup_key(event: ParsedEvent, category: str) -> str:
        correlation_anchor = event.trace_id or event.correlation_id or (event.path if event.status_code and event.status_code >= 500 else "")
        return "|".join(
            [
                event.service or "unknown",
                category,
                event.environment or "unknown",
                correlation_anchor or "global",
            ]
        )

    @staticmethod
    def _build_summary(event: ParsedEvent, category: str) -> str:
        parts = [f"Detected {category.replace('_', ' ')}"]
        if event.service != "unknown":
            parts.append(f"in {event.service}")
        if event.status_code is not None:
            parts.append(f"with status {event.status_code}")
        if event.path:
            parts.append(f"on {event.path}")
        return " ".join(parts)
