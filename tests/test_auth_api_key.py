"""Tests for API Key inbound authentication."""

from unittest.mock import AsyncMock, patch

import pytest
from starlette.testclient import TestClient

# Minimal valid request body for /api/purchase-order/sync.
_SYNC_BODY = {
    "appType": "APP_TEST",
    "formUuid": "FORM-TEST",
    "formInstanceIdList": ["inst001"],
    "systemToken": "token",
    "userId": "user1",
}


class TestApiKeyAuth:
    """API Key authentication protects /api/ routes."""

    def test_no_api_key_returns_401(self, client: TestClient):
        """POST /api/purchase-order/sync without X-API-Key header returns 401."""
        response = client.post("/api/purchase-order/sync", json=_SYNC_BODY)
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid API Key"}

    def test_wrong_api_key_returns_401(self, client: TestClient):
        """POST /api/purchase-order/sync with wrong X-API-Key returns 401."""
        response = client.post(
            "/api/purchase-order/sync",
            json=_SYNC_BODY,
            headers={"X-API-Key": "wrong-key"},
        )
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid API Key"}

    def test_correct_api_key_returns_200(self, client: TestClient):
        """POST /api/purchase-order/sync with correct X-API-Key returns 200."""
        with (
            patch("app.routers.api.fetch_form_instances", new_callable=AsyncMock, return_value=[]),
        ):
            response = client.post(
                "/api/purchase-order/sync",
                json=_SYNC_BODY,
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
