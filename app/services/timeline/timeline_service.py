from __future__ import annotations

from app.schemas.incident import IncidentRecord
from app.schemas.timeline import TimelineEntry


class TimelineService:
    def build(self, incidents: list[IncidentRecord]) -> list[TimelineEntry]:
        ordered = sorted(incidents, key=lambda item: (item.first_seen or item.timestamp or "", item.severity, item.service))
        return [
            TimelineEntry(
                timestamp=item.first_seen or item.timestamp,
                service=item.service,
                category=item.category,
                severity=item.severity,
                summary=item.summary,
                correlation_group=item.correlation_group,
                related_services=item.related_services,
            )
            for item in ordered
        ]
