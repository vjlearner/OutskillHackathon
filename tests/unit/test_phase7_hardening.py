from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_runs_and_incidents_support_pagination_headers() -> None:
    demo = client.post('/api/v1/demo/analyze-sample')
    assert demo.status_code == 200
    run_id = demo.json()['run_id']

    runs = client.get('/api/v1/runs?limit=1&offset=0&status=completed')
    assert runs.status_code == 200
    assert 'X-Total-Count' in runs.headers
    assert len(runs.json()) <= 1

    incidents = client.get(f'/api/v1/runs/{run_id}/incidents?limit=1&offset=0')
    assert incidents.status_code == 200
    assert 'X-Total-Count' in incidents.headers
    assert len(incidents.json()) <= 1


def test_error_envelope_and_security_status() -> None:
    missing = client.get('/api/v1/runs/does-not-exist')
    assert missing.status_code == 404
    payload = missing.json()
    assert 'error' in payload
    assert payload['error']['code'] == 404

    config = client.get('/config/status')
    assert config.status_code == 200
    body = config.json()
    assert 'security' in body
    assert body['security']['enabled'] is False
