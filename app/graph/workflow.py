from __future__ import annotations

from textwrap import dedent
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.core.config import settings
from app.graph.nodes import WorkflowNodes
from app.graph.state import WorkflowState


class AnalysisWorkflow:
    def __init__(self) -> None:
        self.nodes = WorkflowNodes()
        self.graph = self._build_graph().compile()

    def _build_graph(self) -> StateGraph:
        graph = StateGraph(WorkflowState)
        graph.add_node("parse_logs", self.nodes.parse_logs)
        graph.add_node("classify_incidents", self.nodes.classify_incidents)
        graph.add_node("dedup_group_incidents", self.nodes.dedup_group_incidents)
        graph.add_node("correlate_incidents", self.nodes.correlate_incidents)
        graph.add_node("build_timeline", self.nodes.build_timeline)
        graph.add_node("summarize_root_cause", self.nodes.summarize_root_cause)
        graph.add_node("apply_remediation", self.nodes.apply_remediation)
        graph.add_node("build_cookbook", self.nodes.build_cookbook)
        graph.add_node("prepare_jira_candidates", self.nodes.prepare_jira_candidates)
        graph.add_node("send_slack", self.nodes.send_slack)
        graph.add_node("skip_slack", self.nodes.skip_slack)
        graph.add_node("create_jira", self.nodes.create_jira)
        graph.add_node("skip_jira", self.nodes.skip_jira)

        graph.add_edge(START, "parse_logs")
        graph.add_edge("parse_logs", "classify_incidents")
        graph.add_edge("classify_incidents", "dedup_group_incidents")
        graph.add_edge("dedup_group_incidents", "correlate_incidents")
        graph.add_edge("correlate_incidents", "build_timeline")
        graph.add_edge("build_timeline", "summarize_root_cause")
        graph.add_edge("summarize_root_cause", "apply_remediation")
        graph.add_edge("apply_remediation", "build_cookbook")
        graph.add_edge("build_cookbook", "prepare_jira_candidates")

        graph.add_conditional_edges(
            "prepare_jira_candidates",
            self._route_slack,
            {"send_slack": "send_slack", "skip_slack": "skip_slack"},
        )
        graph.add_conditional_edges(
            "send_slack",
            self._route_jira,
            {"create_jira": "create_jira", "skip_jira": "skip_jira"},
        )
        graph.add_conditional_edges(
            "skip_slack",
            self._route_jira,
            {"create_jira": "create_jira", "skip_jira": "skip_jira"},
        )
        graph.add_edge("create_jira", END)
        graph.add_edge("skip_jira", END)
        return graph

    @staticmethod
    def _route_slack(_: WorkflowState) -> str:
        return "send_slack" if settings.integrations.slack.enabled else "skip_slack"

    @staticmethod
    def _route_jira(state: WorkflowState) -> str:
        if settings.integrations.jira.enabled and state.get("jira_candidates"):
            return "create_jira"
        return "skip_jira"

    def get_mermaid_diagram(self) -> str:
        slack_label = "Enabled" if settings.integrations.slack.enabled else "Disabled"
        jira_label = "Enabled" if settings.integrations.jira.enabled else "Disabled"
        llm_label = f"LLM: {'On' if settings.llm.enabled else 'Off'} / {'Mock' if settings.llm.mock_mode else settings.llm.model}"
        return dedent(f"""
        flowchart TD
            start([Start]) --> parse_logs[Parse Logs\nJSON, plain text, NGINX]
            parse_logs --> classify_incidents[Classify Incidents]
            classify_incidents --> dedup_group_incidents[Deduplicate and Group]
            dedup_group_incidents --> correlate_incidents[Correlate by Trace, Request, and Time Window]
            correlate_incidents --> build_timeline[Build Incident Timeline]
            build_timeline --> summarize_root_cause[Probable Root Cause Rollup]
            summarize_root_cause --> apply_remediation[Apply Remediation\n{llm_label}]
            apply_remediation --> build_cookbook[Build Cookbook]
            build_cookbook --> prepare_jira_candidates[Prepare Jira Candidates]

            prepare_jira_candidates --> slack_enabled{{Slack {slack_label}?}}
            slack_enabled -->|Yes| send_slack[Send Slack]
            slack_enabled -->|No| skip_slack[Skip Slack]

            send_slack --> jira_enabled{{Jira {jira_label} and Critical Findings?}}
            skip_slack --> jira_enabled

            jira_enabled -->|Yes| create_jira[Create Jira]
            jira_enabled -->|No| skip_jira[Skip Jira]

            create_jira --> end([End])
            skip_jira --> end

            classDef decision fill:#fff4cc,stroke:#b38f00,stroke-width:1px;
            classDef terminal fill:#e8f5e9,stroke:#2e7d32,stroke-width:1px;
            class slack_enabled,jira_enabled decision;
            class start,end terminal;
        """).strip()

    def run(self, run_id: str, filename: str, lines: list[str]) -> dict[str, Any]:
        initial_state: WorkflowState = {
            "run_id": run_id,
            "filename": filename,
            "lines": lines,
            "node_trace": [],
            "errors": [],
            "slack_status": "pending",
            "jira_status": "pending",
        }
        result = self.graph.invoke(initial_state)
        return {
            "incidents": result.get("incidents", []),
            "cookbook_markdown": result.get("cookbook_markdown", ""),
            "slack_status": result.get("slack_status", "skipped"),
            "jira_status": result.get("jira_status", "skipped"),
            "node_trace": result.get("node_trace", []),
            "critical_count": result.get("critical_count", 0),
            "grouped_count": result.get("grouped_count", 0),
            "correlation_groups": result.get("correlation_groups", 0),
            "timeline": result.get("timeline", []),
            "root_cause": result.get("root_cause"),
        }
