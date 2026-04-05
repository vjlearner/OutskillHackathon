from __future__ import annotations

from collections import defaultdict

from app.schemas.incident import IncidentRecord


class CorrelationService:
    def correlate(self, incidents: list[IncidentRecord]) -> list[IncidentRecord]:
        groups: dict[str, list[IncidentRecord]] = defaultdict(list)
        for incident in incidents:
            key = self._correlation_key(incident)
            groups[key].append(incident)

        for key, grouped in groups.items():
            if len(grouped) <= 1 and key.startswith("solo:"):
                continue
            related_services = sorted({item.service for item in grouped if item.service != "unknown"})
            related_ids = [item.incident_id for item in grouped]
            for item in grouped:
                item.correlation_group = key.replace("solo:", "")
                item.related_services = related_services
                item.related_incident_ids = [rid for rid in related_ids if rid != item.incident_id]
        return incidents

    @staticmethod
    def _correlation_key(incident: IncidentRecord) -> str:
        if incident.trace_id:
            return f"trace:{incident.trace_id}"
        if incident.correlation_id:
            return f"corr:{incident.correlation_id}"
        ts_prefix = incident.timestamp[:16] if incident.timestamp else "unknown"
        if incident.status_code and incident.status_code >= 500:
            path = incident.path or "unknown"
            return f"window:{incident.environment}:{incident.category}:{path}:{ts_prefix}"
        return f"solo:{incident.incident_id}"
