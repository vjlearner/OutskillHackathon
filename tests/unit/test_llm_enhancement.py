from app.graph.workflow import AnalysisWorkflow
from app.services.ingestion.reader import LogReader


def test_workflow_adds_llm_enhanced_fields(tmp_path):
    sample = tmp_path / "sample.log"
    sample.write_text(
        "2026-04-04T10:00:00Z level=ERROR service=payment-service env=prod host=n1 container=c1 db timeout\n"
    )
    loaded = LogReader().load_file(str(sample))
    result = AnalysisWorkflow().run(run_id="run_test", filename=loaded.filename, lines=loaded.lines)
    incident = result["incidents"][0]
    assert incident.remediation is not None
    assert incident.remediation.operator_summary
    assert incident.remediation.source in {"llm", "rule"}
    assert result["cookbook_markdown"]
