from app.graph.workflow import AnalysisWorkflow


def test_workflow_runs_and_skips_integrations_by_default() -> None:
    workflow = AnalysisWorkflow()
    result = workflow.run(
        run_id="run_1",
        filename="sample.log",
        lines=[
            "2026-04-05T10:00:00Z service=auth-service env=prod host=node1 container=auth trace_id=tr1 ERROR auth failed for user",
            "2026-04-05T10:00:02Z service=auth-service env=prod host=node1 container=auth trace_id=tr1 ERROR auth failed for user",
        ],
    )
    assert result["slack_status"] == "skipped"
    assert result["jira_status"] == "skipped"
    assert result["grouped_count"] >= 1
    assert "correlate_incidents" in result["node_trace"]
    assert result["incidents"][0].correlation_group is not None
