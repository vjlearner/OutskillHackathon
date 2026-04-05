from __future__ import annotations

from app.schemas.incident import IncidentRecord


class GrouperService:
    def group(self, incidents: list[IncidentRecord]) -> list[IncidentRecord]:
        grouped: dict[str, IncidentRecord] = {}
        for incident in incidents:
            if incident.dedup_key not in grouped:
                grouped[incident.dedup_key] = incident
                continue
            existing = grouped[incident.dedup_key]
            existing.count += 1
            existing.raw_log_refs.extend(incident.raw_log_refs)
            existing.confidence = min(0.99, max(existing.confidence, incident.confidence) + 0.01)
            existing.first_seen = min(filter(None, [existing.first_seen, incident.first_seen]))
            existing.last_seen = max(filter(None, [existing.last_seen, incident.last_seen]))
            existing.related_services = sorted(set(existing.related_services + incident.related_services))
            if incident.sample_messages:
                merged_samples = existing.sample_messages + incident.sample_messages
                existing.sample_messages = merged_samples[:3]
        return list(grouped.values())
