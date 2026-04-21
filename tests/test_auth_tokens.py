"""Tests for Kingdee and DingTalk token lifecycle managers."""

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest


# ---------------------------------------------------------------------------
# KingdeeTokenManager tests
# ---------------------------------------------------------------------------


class TestKingdeeTokenManager:
    """Kingdee token manager: lazy load, cache, refresh, lock, failure."""

    def test_lazy_load(self):
        """Fresh manager has no token and zero expiry (D-06)."""
        from app.auth.kingdee import KingdeeTokenManager

        mgr = KingdeeTokenManager()
        assert mgr._token is None
        assert mgr._expires_at == 0.0

    @pytest.mark.asyncio
    async def test_cached_token_no_http_call(self):
        """get_token() returns cached token without HTTP call when valid (D-10)."""
        from app.auth.kingdee import KingdeeTokenManager

        mgr = KingdeeTokenManager()
        mgr._token = "cached-kingdee-token"
        mgr._expires_at = time.monotonic() + 3600  # 1 hour from now

        with patch.object(mgr, "_fetch_token", new_callable=AsyncMock) as mock_fetch:
            token = await mgr.get_token()

        assert token == "cached-kingdee-token"
        mock_fetch.assert_not_called()

    @pytest.mark.asyncio
    async def test_near_expiry_refreshes(self):
        """get_token() fetches new token when remaining time < 10 minutes (D-07)."""
        from app.auth.kingdee import KingdeeTokenManager

        mgr = KingdeeTokenManager()
        mgr._token = "old-token"
        mgr._expires_at = time.monotonic() + 300  # 5 min, within margin

        with patch.object(mgr, "_fetch_token", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = "new-token"
            token = await mgr.get_token()

        assert token == "new-token"
        mock_fetch.assert_called_once()

    @pytest.mark.asyncio
    async def test_expired_refreshes(self):
        """get_token() fetches new token when token is fully expired."""
        from app.auth.kingdee import KingdeeTokenManager

        mgr = KingdeeTokenManager()
        mgr._token = "expired-token"
        mgr._expires_at = time.monotonic() - 100  # expired

        with patch.object(mgr, "_fetch_token", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = "fresh-token"
            token = await mgr.get_token()

        assert token == "fresh-token"
        mock_fetch.assert_called_once()

    @pytest.mark.asyncio
    async def test_force_refresh(self):
        """force_refresh() always fetches new token regardless of cache (D-08)."""
        from app.auth.kingdee import KingdeeTokenManager

        mgr = KingdeeTokenManager()
        mgr._token = "still-valid-token"
        mgr._expires_at = time.monotonic() + 3600

        with patch.object(mgr, "_fetch_token", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = "forced-token"
            token = await mgr.force_refresh()

        assert token == "forced-token"
        mock_fetch.assert_called_once()

    @pytest.mark.asyncio
    async def test_fetch_failure_logs_and_raises(self):
        """_fetch_token failure logs WARNING and raises exception (D-05)."""
        from app.auth.kingdee import KingdeeTokenManager

        mgr = KingdeeTokenManager()

        with patch("app.auth.kingdee.httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client.post = AsyncMock(
                side_effect=httpx.HTTPStatusError(
                    "500", request=MagicMock(), response=MagicMock(status_code=500)
                )
            )
            mock_client_cls.return_value = mock_client

            with pytest.raises(httpx.HTTPStatusError):
                await mgr._fetch_token()

    @pytest.mark.asyncio
    async def test_lock_prevents_concurrent_fetches(self):
        """Two concurrent get_token() calls result in only one HTTP request (D-09)."""
        from app.auth.kingdee import KingdeeTokenManager

        mgr = KingdeeTokenManager()
        call_count = 0
        fetch_event = asyncio.Event()

        async def slow_fetch():
            nonlocal call_count
            call_count += 1
            await fetch_event.wait()
            mgr._token = f"token-{call_count}"
            mgr._expires_at = time.monotonic() + 7200
            return mgr._token

        with patch.object(mgr, "_fetch_token", side_effect=slow_fetch):
            # Launch two concurrent calls
            task1 = asyncio.create_task(mgr.get_token())
            task2 = asyncio.create_task(mgr.get_token())

            # Allow fetch to complete
            await asyncio.sleep(0.05)
            fetch_event.set()

            await asyncio.gather(task1, task2)

        assert call_count == 1


# ---------------------------------------------------------------------------
# DingTalkTokenManager tests
# ---------------------------------------------------------------------------


class TestDingTalkTokenManager:
    """DingTalk token manager: lazy load, cache, lock, failure."""

    def test_lazy_load(self):
        """Fresh manager has no token (D-06)."""
        from app.auth.dingtalk import DingTalkTokenManager

        mgr = DingTalkTokenManager()
        assert mgr._token is None
        assert mgr._expires_at == 0.0

    @pytest.mark.asyncio
    async def test_cached_token_no_http_call(self):
        """get_token() returns cached token without HTTP call (D-10)."""
        from app.auth.dingtalk import DingTalkTokenManager

        mgr = DingTalkTokenManager()
        mgr._token = "cached-dingtalk-token"
        mgr._expires_at = time.monotonic() + 3600

        with patch.object(mgr, "_fetch_token", new_callable=AsyncMock) as mock_fetch:
            token = await mgr.get_token()

        assert token == "cached-dingtalk-token"
        mock_fetch.assert_not_called()

    @pytest.mark.asyncio
    async def test_fetch_failure_logs_and_raises(self):
        """_fetch_token failure logs WARNING and raises exception (D-05)."""
        from app.auth.dingtalk import DingTalkTokenManager

        mgr = DingTalkTokenManager()

        with patch("app.auth.dingtalk.httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client.post = AsyncMock(
                side_effect=httpx.HTTPStatusError(
                    "500", request=MagicMock(), response=MagicMock(status_code=500)
                )
            )
            mock_client_cls.return_value = mock_client

            with pytest.raises(httpx.HTTPStatusError):
                await mgr._fetch_token()

    @pytest.mark.asyncio
    async def test_lock_prevents_concurrent_fetches(self):
        """Concurrent calls result in only one HTTP request (D-09)."""
        from app.auth.dingtalk import DingTalkTokenManager

        mgr = DingTalkTokenManager()
        call_count = 0
        fetch_event = asyncio.Event()

        async def slow_fetch():
            nonlocal call_count
            call_count += 1
            await fetch_event.wait()
            mgr._token = f"token-{call_count}"
            mgr._expires_at = time.monotonic() + 7200
            return mgr._token

        with patch.object(mgr, "_fetch_token", side_effect=slow_fetch):
            task1 = asyncio.create_task(mgr.get_token())
            task2 = asyncio.create_task(mgr.get_token())

            await asyncio.sleep(0.05)
            fetch_event.set()

            await asyncio.gather(task1, task2)

        assert call_count == 1


# ---------------------------------------------------------------------------
# Config tests
# ---------------------------------------------------------------------------


class TestKingdeeIdentityConfig:
    """KINGDEE_IDENTITY config field."""

    def test_config_has_kingdee_identity(self):
        """Settings class includes KINGDEE_IDENTITY field."""
        from app.core.config import Settings

        assert hasattr(Settings, "model_fields")
        assert "KINGDEE_IDENTITY" in Settings.model_fields
