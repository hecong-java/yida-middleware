"""Tests for the configuration module (app.core.config)."""

import os

import pytest
from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


# Import only the *class*, not the module-level singleton, so we can test
# instantiation under controlled env conditions.
from app.core.config import Settings


REQUIRED_VARS = {
    "API_KEY": "my-api-key",
    "KINGDEE_HOST": "https://kingdee.example.com",
    "KINGDEE_APP_ID": "kid123",
    "KINGDEE_APP_SECRET": "ksec123",
    "DINGTALK_APP_KEY": "did123",
    "DINGTALK_APP_SECRET": "dsec123",
}


def test_config_loads_from_env(monkeypatch):
    """Settings() with valid env vars loads all fields correctly."""
    for key, value in REQUIRED_VARS.items():
        monkeypatch.setenv(key, value)

    s = Settings()

    assert s.API_KEY == "my-api-key"
    assert s.KINGDEE_HOST == "https://kingdee.example.com"
    assert s.KINGDEE_APP_ID == "kid123"
    assert s.KINGDEE_APP_SECRET == "ksec123"
    assert s.DINGTALK_APP_KEY == "did123"
    assert s.DINGTALK_APP_SECRET == "dsec123"


def test_config_missing_required_var_raises(monkeypatch):
    """Settings() raises ValidationError when a required env var is missing."""
    # Set all required vars first, then remove one
    for key, value in REQUIRED_VARS.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("API_KEY")

    with pytest.raises(ValidationError):
        Settings()


def test_config_default_values(monkeypatch):
    """Settings() uses correct defaults for optional fields."""
    for key, value in REQUIRED_VARS.items():
        monkeypatch.setenv(key, value)

    # Ensure optional vars are not set
    for optional_key in ("DINGTALK_HOST", "YIDA_HOST", "LOG_LEVEL", "SERVER_PORT"):
        monkeypatch.delenv(optional_key, raising=False)

    s = Settings()

    assert s.DINGTALK_HOST == "https://oapi.dingtalk.com"
    assert s.YIDA_HOST == "https://api.dingtalk.com"
    assert s.LOG_LEVEL == "INFO"
    assert s.SERVER_PORT == 8000


def test_config_server_port_is_int(monkeypatch):
    """SERVER_PORT is parsed as int, not string."""
    for key, value in REQUIRED_VARS.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("SERVER_PORT", "9000")

    s = Settings()

    assert s.SERVER_PORT == 9000
    assert isinstance(s.SERVER_PORT, int)
