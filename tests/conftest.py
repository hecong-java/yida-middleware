"""Shared test fixtures for the YiDa-Kingdee Middleware test suite."""

import os

import pytest
from starlette.testclient import TestClient


# ---------------------------------------------------------------------------
# IMPORTANT: Set required env vars at *module level* (not inside a fixture).
#
# The ``app.core.config`` module contains a module-level singleton
# ``settings = Settings()`` which runs at import time. Pytest collects and
# imports all test modules *before* session-scoped fixtures execute, so any
# ``from app.core.config import ...`` or ``from app.main import ...`` would
# fail with ValidationError unless env vars are already present.
# ---------------------------------------------------------------------------
REQUIRED_ENV = {
    "API_KEY": "test-api-key",
    "KINGDEE_HOST": "https://kingdee-test.example.com",
    "KINGDEE_APP_ID": "test_kingdee_app_id",
    "KINGDEE_APP_SECRET": "test_kingdee_app_secret",
    "DINGTALK_APP_KEY": "test_dingtalk_app_key",
    "DINGTALK_APP_SECRET": "test_dingtalk_app_secret",
    "KINGDEE_IDENTITY": "test_kingdee_identity",
}

# Preserve originals so we can restore them after the test session.
_SAVED_ENV: dict[str, str | None] = {}
for _key, _value in REQUIRED_ENV.items():
    _SAVED_ENV[_key] = os.environ.get(_key)
    os.environ[_key] = _value


def pytest_sessionfinish(session, exitstatus):
    """Restore original environment after test session ends."""
    for key, original in _SAVED_ENV.items():
        if original is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = original


@pytest.fixture()
def client():
    """Return a ``TestClient`` wrapping the FastAPI application."""
    from app.main import app

    return TestClient(app)
