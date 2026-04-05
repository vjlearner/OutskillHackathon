from app.graph.workflow import AnalysisWorkflow


def test_workflow_mermaid_contains_config_labels():
    mermaid = AnalysisWorkflow().get_mermaid_diagram()
    assert "Slack" in mermaid
    assert "Jira" in mermaid
    assert "LLM:" in mermaid
