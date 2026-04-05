from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_export_and_artifact_endpoints() -> None:
    response = client.post('/api/v1/demo/analyze-sample')
    assert response.status_code == 200
    run_id = response.json()['run_id']

    artifacts = client.get(f'/api/v1/runs/{run_id}/artifacts')
    assert artifacts.status_code == 200
    types = {item['artifact_type'] for item in artifacts.json()['artifacts']}
    assert {'timeline', 'root_cause', 'cookbook_markdown', 'run_export_json', 'run_export_markdown'}.issubset(types)

    export_json = client.get(f'/api/v1/runs/{run_id}/export/json')
    assert export_json.status_code == 200
    payload = export_json.json()
    assert payload['run_id'] == run_id
    assert 'timeline' in payload
    assert 'root_cause' in payload

    export_md = client.get(f'/api/v1/runs/{run_id}/export/markdown')
    assert export_md.status_code == 200
    assert '# Incident Analysis Report:' in export_md.text
    assert '## Root Cause' in export_md.text
