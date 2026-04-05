from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_timeline_and_root_cause_endpoints() -> None:
    response = client.post("/api/v1/demo/analyze-sample")
    assert response.status_code == 200
    run_id = response.json()["run_id"]

    timeline = client.get(f"/api/v1/runs/{run_id}/timeline")
    assert timeline.status_code == 200
    assert isinstance(timeline.json(), list)

    root = client.get(f"/api/v1/runs/{run_id}/root-cause")
    assert root.status_code == 200
    payload = root.json()
    assert "probable_category" in payload
    assert "summary" in payload
