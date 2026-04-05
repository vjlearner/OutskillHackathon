from __future__ import annotations

from collections import defaultdict

from app.schemas.incident import IncidentRecord
from app.schemas.timeline import RootCauseSummary


SEVERITY_WEIGHT = {"critical": 4.0, "high": 3.0, "medium": 2.0, "low": 1.0}


class RootCauseService:
    def summarize(self, incidents: list[IncidentRecord]) -> RootCauseSummary:
        if not incidents:
            return RootCauseSummary(summary="No incidents available for root-cause analysis.")

        buckets: dict[str, list[IncidentRecord]] = defaultdict(list)
        for incident in incidents:
            key = incident.correlation_group or incident.category
            buckets[key].append(incident)

        best_key = max(buckets, key=lambda key: self._score_group(buckets[key]))
        winning = buckets[best_key]
        primary = self._select_primary_incident(winning)
        impacted_services = sorted({item.service for item in winning if item.service != "unknown"})
        evidence = []
        for item in winning[:4]:
            snippet = item.sample_messages[0] if item.sample_messages else item.summary
            evidence.append(f"{item.service}: {snippet[:160]}")

        correlation_note = (
            f" Correlated across {len(impacted_services)} service(s) via {primary.correlation_group}."
            if primary.correlation_group else ""
        )
        return RootCauseSummary(
            probable_category=primary.category,
            severity=primary.severity,
            confidence=round(min(0.98, max(item.confidence for item in winning)), 2),
            summary=(
                f"Probable root cause is {primary.category.replace('_', ' ')} centered on {primary.service}."
                f" {len(winning)} related incident(s) support this rollup.{correlation_note}"
            ).strip(),
            impacted_services=impacted_services,
            supporting_incident_ids=[item.incident_id for item in winning],
            evidence=evidence,
        )

    def _score_group(self, incidents: list[IncidentRecord]) -> float:
        score = 0.0
        for item in incidents:
            score += SEVERITY_WEIGHT.get(str(item.severity), 1.0) * max(item.count, 1) * max(item.confidence, 0.5)
        related_services = len({item.service for item in incidents if item.service != "unknown"})
        score += related_services * 0.5
        return score

    @staticmethod
    def _select_primary_incident(incidents: list[IncidentRecord]) -> IncidentRecord:
        return max(
            incidents,
            key=lambda item: (
                SEVERITY_WEIGHT.get(str(item.severity), 1.0),
                item.count,
                item.confidence,
            ),
        )
