"""Tests for the GET /health endpoint."""


def test_health_returns_ok(client):
    """GET /health returns 200 and body {"status": "ok"}."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_is_json(client):
    """GET /health response content-type is application/json."""
    response = client.get("/health")
    assert "application/json" in response.headers["content-type"]
