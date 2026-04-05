from app.graph.workflow import AnalysisWorkflow


def test_workflow_correlates_shared_trace_ids() -> None:
    workflow = AnalysisWorkflow()
    result = workflow.run(
        run_id="run_test",
        filename="test.log",
        lines=[
            '2026-04-05T10:00:00Z service=api-gateway env=prod trace_id=abc123 ERROR upstream unavailable status=503 path=/checkout',
            '2026-04-05T10:00:01Z service=payment-service env=prod trace_id=abc123 ERROR db timeout while processing payment',
        ],
    )
    incidents = result["incidents"]
    assert len(incidents) == 2
    assert "correlate_incidents" in result["node_trace"]
    assert incidents[0].correlation_group == incidents[1].correlation_group
    assert "payment-service" in incidents[0].related_services or "api-gateway" in incidents[1].related_services
