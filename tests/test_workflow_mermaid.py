from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_workflow_mermaid_endpoint() -> None:
    response = client.get('/api/v1/workflow/mermaid')
    assert response.status_code == 200
    body = response.json()
    assert body['title'] == 'Incident Analysis Workflow'
    assert 'flowchart TD' in body['mermaid']
    assert 'send_slack' in body['mermaid']
    assert 'create_jira' in body['mermaid']


def test_workflow_mermaid_view_endpoint() -> None:
    response = client.get('/api/v1/workflow/mermaid/view')
    assert response.status_code == 200
    assert 'Incident Analysis Workflow' in response.text
    assert 'mermaid' in response.text
