from fastapi.testclient import TestClient


def test_health_check_ok(client: TestClient) -> None:
    """Verifica que GET /health responda 200 OK con conexión activa a PostgreSQL."""
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
