from app.graph.workflow import AnalysisWorkflow


def test_workflow_builds_timeline_and_root_cause() -> None:
    workflow = AnalysisWorkflow()
    result = workflow.run(
        run_id="run_timeline",
        filename="sample.log",
        lines=[
            "2026-04-05T10:00:00Z service=api-gateway env=prod trace_id=abc123 ERROR upstream unavailable status=503 path=/checkout",
            "2026-04-05T10:00:01Z service=payment-service env=prod trace_id=abc123 ERROR db timeout while processing payment",
            "2026-04-05T10:00:02Z service=payment-service env=prod trace_id=abc123 ERROR connection pool exhausted",
        ],
    )
    assert "build_timeline" in result["node_trace"]
    assert "summarize_root_cause" in result["node_trace"]
    assert len(result["timeline"]) == 2
    assert result["timeline"][0].timestamp <= result["timeline"][1].timestamp
    root_cause = result["root_cause"]
    assert root_cause.probable_category in {"database_timeout", "dependency_unavailable"}
    assert root_cause.impacted_services
    assert root_cause.supporting_incident_ids
