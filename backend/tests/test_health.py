from fastapi.testclient import TestClient

from app import main


def test_health_endpoint_ok(monkeypatch) -> None:
    monkeypatch.setattr(main, "check_database_connection", lambda: True)
    client = TestClient(main.app)

    response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "ok"
    assert payload["project"] == "Dossiê do Futebol"
