from __future__ import annotations

from typing import Any

from app.core.config import settings
from app.services.classifier.classifier_service import ClassifierService
from app.services.cookbook.cookbook_service import CookbookService
from app.services.correlation.correlation_service import CorrelationService
from app.services.dedup.grouper import GrouperService
from app.services.notifications.slack_service import SlackService
from app.services.root_cause.root_cause_service import RootCauseService
from app.services.parser.parser_service import ParserService
from app.services.remediation.remediation_service import RemediationService
from app.services.ticketing.jira_service import JiraService
from app.services.timeline.timeline_service import TimelineService


class WorkflowNodes:
    def __init__(self) -> None:
        self.parser = ParserService()
        self.classifier = ClassifierService()
        self.grouper = GrouperService()
        self.correlation = CorrelationService()
        self.timeline = TimelineService()
        self.root_cause = RootCauseService()
        self.remediation = RemediationService()
        self.cookbook = CookbookService()
        self.slack = SlackService()
        self.jira = JiraService()

    @staticmethod
    def _trace(state: dict[str, Any], node_name: str) -> dict[str, Any]:
        trace = list(state.get("node_trace", []))
        trace.append(node_name)
        return {"node_trace": trace}

    def parse_logs(self, state: dict[str, Any]) -> dict[str, Any]:
        parsed = self.parser.parse(state.get("lines", []))
        return {
            **self._trace(state, "parse_logs"),
            "parsed_events": [event.to_dict() for event in parsed],
        }

    def classify_incidents(self, state: dict[str, Any]) -> dict[str, Any]:
        parsed_events = self.parser.parse(state.get("lines", [])) if not state.get("parsed_events") else [
            self.parser.parsed_event_from_dict(item) for item in state.get("parsed_events", [])
        ]
        incidents = self.classifier.classify(
            run_id=state["run_id"],
            filename=state["filename"],
            events=parsed_events,
        )
        return {
            **self._trace(state, "classify_incidents"),
            "incidents": incidents,
            "critical_count": sum(1 for incident in incidents if incident.severity == "critical"),
        }

    def dedup_group_incidents(self, state: dict[str, Any]) -> dict[str, Any]:
        incidents = state.get("incidents", [])
        if settings.analysis.enable_deduplication or settings.analysis.enable_grouping:
            incidents = self.grouper.group(incidents)
        grouped_count = sum(1 for incident in incidents if incident.count > 1)
        return {
            **self._trace(state, "dedup_group_incidents"),
            "incidents": incidents,
            "grouped_count": grouped_count,
        }

    def correlate_incidents(self, state: dict[str, Any]) -> dict[str, Any]:
        incidents = self.correlation.correlate(state.get("incidents", []))
        correlation_groups = len({item.correlation_group for item in incidents if item.correlation_group})
        return {
            **self._trace(state, "correlate_incidents"),
            "incidents": incidents,
            "correlation_groups": correlation_groups,
        }


    def build_timeline(self, state: dict[str, Any]) -> dict[str, Any]:
        timeline = self.timeline.build(state.get("incidents", []))
        return {
            **self._trace(state, "build_timeline"),
            "timeline": timeline,
        }

    def summarize_root_cause(self, state: dict[str, Any]) -> dict[str, Any]:
        summary = self.root_cause.summarize(state.get("incidents", []))
        return {
            **self._trace(state, "summarize_root_cause"),
            "root_cause": summary,
        }

    def apply_remediation(self, state: dict[str, Any]) -> dict[str, Any]:
        incidents = self.remediation.apply(state.get("incidents", []))
        return {
            **self._trace(state, "apply_remediation"),
            "incidents": incidents,
        }

    def build_cookbook(self, state: dict[str, Any]) -> dict[str, Any]:
        markdown = self.cookbook.build(run_id=state["run_id"], incidents=state.get("incidents", []))
        return {
            **self._trace(state, "build_cookbook"),
            "cookbook_markdown": markdown,
        }

    def prepare_jira_candidates(self, state: dict[str, Any]) -> dict[str, Any]:
        candidates = [
            item for item in state.get("incidents", [])
            if item.severity in settings.analysis.critical_severity_levels
            and item.confidence >= settings.analysis.jira_confidence_threshold
        ]
        return {
            **self._trace(state, "prepare_jira_candidates"),
            "jira_candidates": candidates,
        }

    def send_slack(self, state: dict[str, Any]) -> dict[str, Any]:
        status = self.slack.send_summary(run_id=state["run_id"], incidents=state.get("incidents", []))
        incidents = state.get("incidents", [])
        for incident in incidents:
            incident.slack_status = status
        return {
            **self._trace(state, "send_slack"),
            "incidents": incidents,
            "slack_status": status,
        }

    def skip_slack(self, state: dict[str, Any]) -> dict[str, Any]:
        incidents = state.get("incidents", [])
        for incident in incidents:
            incident.slack_status = "skipped"
        return {
            **self._trace(state, "skip_slack"),
            "incidents": incidents,
            "slack_status": "skipped",
        }

    def create_jira(self, state: dict[str, Any]) -> dict[str, Any]:
        candidates = state.get("jira_candidates", [])
        status = self.jira.create_tickets(candidates)
        incidents = state.get("incidents", [])
        candidate_ids = {candidate.incident_id for candidate in candidates}
        for incident in incidents:
            incident.jira_status = status if incident.incident_id in candidate_ids else "not_created"
        return {
            **self._trace(state, "create_jira"),
            "incidents": incidents,
            "jira_status": status,
        }

    def skip_jira(self, state: dict[str, Any]) -> dict[str, Any]:
        incidents = state.get("incidents", [])
        for incident in incidents:
            if incident.jira_status == "pending":
                incident.jira_status = "skipped"
        return {
            **self._trace(state, "skip_jira"),
            "incidents": incidents,
            "jira_status": "skipped",
        }
