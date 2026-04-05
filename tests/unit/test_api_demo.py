from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_demo_endpoint_works():
    response = client.post("/api/v1/demo/analyze-sample")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["summary"]["total_incidents"] >= 1
    assert "node_trace" in payload
