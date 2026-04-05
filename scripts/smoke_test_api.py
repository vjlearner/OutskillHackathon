from fastapi.testclient import TestClient

from app.main import app


if __name__ == "__main__":
    client = TestClient(app)
    response = client.post("/api/v1/demo/analyze-sample")
    print({"status_code": response.status_code, "payload": response.json()})
