"""Tests for API Key inbound authentication."""

import pytest
from starlette.testclient import TestClient


class TestApiKeyAuth:
    """API Key authentication protects /api/ routes."""

    def test_no_api_key_returns_401(self, client: TestClient):
        """POST /api/test without X-API-Key header returns 401."""
        response = client.post("/api/test")
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid API Key"}

    def test_wrong_api_key_returns_401(self, client: TestClient):
        """POST /api/test with wrong X-API-Key returns 401."""
        response = client.post(
            "/api/test",
            headers={"X-API-Key": "wrong-key"},
        )
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid API Key"}

    def test_correct_api_key_returns_200(self, client: TestClient):
        """POST /api/test with correct X-API-Key returns 200."""
        response = client.post(
            "/api/test",
            headers={"X-API-Key": "test-api-key"},
        )
        assert response.status_code == 200

    def test_health_no_auth_required(self, client: TestClient):
        """GET /health works without any API key."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_docs_no_auth_required(self, client: TestClient):
        """GET /docs works without any API key."""
        response = client.get("/docs")
        assert response.status_code == 200
