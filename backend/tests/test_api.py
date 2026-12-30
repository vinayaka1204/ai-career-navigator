from fastapi.testclient import TestClient
from app.main import app


def test_root_and_health_endpoints():
    client = TestClient(app)
    r_root = client.get("/")
    assert r_root.status_code == 200
    assert r_root.json()["name"] == "AI Career Navigator"

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"
