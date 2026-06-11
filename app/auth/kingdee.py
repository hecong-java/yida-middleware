"""Kingdee K3 Cloud OAuth2 token lifecycle manager."""

import asyncio
import time
import uuid
from typing import Optional

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger("app.auth.kingdee")


class KingdeeTokenManager:
    """Manages Kingdee K3 Cloud access_token with lazy-load, passive refresh, lock protection.

    D-06: Lazy -- no token fetch at startup.
    D-07: Passive refresh -- checks remaining validity before each use, refreshes if < 10 min.
    D-08: force_refresh() for 401 retry pattern.
    D-09: asyncio.Lock prevents concurrent refresh races.
    D-10: Token cached in memory as module-level singleton.
    """

    REFRESH_MARGIN_SECONDS = 600  # 10 minutes (D-07)

    def __init__(self) -> None:
        self._token: Optional[str] = None
        self._expires_at: float = 0.0
        self._lock = asyncio.Lock()

    async def get_token(self) -> str:
        """Return a valid token, refreshing if near expiry. Lock-protected."""
        if self._token and time.monotonic() < self._expires_at - self.REFRESH_MARGIN_SECONDS:
            return self._token

        async with self._lock:
            # Double-check after acquiring lock
            if self._token and time.monotonic() < self._expires_at - self.REFRESH_MARGIN_SECONDS:
                return self._token
            return await self._fetch_token()

    async def force_refresh(self) -> str:
        """Force token refresh (for 401 retry, per D-08). Bypasses cache."""
        async with self._lock:
            return await self._fetch_token()

    async def _fetch_token(self) -> str:
        """Call Kingdee OAuth2 endpoint. WARNING on failure per D-05."""
        url = f"{settings.KINGDEE_HOST}/kapi/oauth2/getToken"
        body = {
            "client_id": settings.KINGDEE_APP_ID,
            "client_secret": settings.KINGDEE_APP_SECRET,
            "username": settings.KINGDEE_USERNAME,
            "accountId": settings.KINGDEE_ACCOUNT_ID,
            "nonce": uuid.uuid4().hex,
            "timestamp": str(int(time.time() * 1000)),
            "language": "zh_CN",
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=body)
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            logger.warning("kingdee_token_fetch_failed", error=str(exc))
            raise

        logger.info("kingdee_token_response", keys=list(data.keys()), data=data)

        # Kingdee different versions return different field names:
        # - v2: {"access_token": "xxx", "expires_in": 7200}
        # - Older: {"data": {"access_token": "xxx"}} or {"token": "xxx"}
        if "access_token" in data:
            self._token = data["access_token"]
        elif "data" in data and isinstance(data["data"], dict) and "access_token" in data["data"]:
            self._token = data["data"]["access_token"]
        elif "token" in data:
            self._token = data["token"]
        else:
            logger.error("kingdee_token_unexpected_format", response=data)
            raise ValueError(f"Unexpected Kingdee token response, keys: {list(data.keys())}")

        expires_in = data.get("expires_in", 7200)
        self._expires_at = time.monotonic() + expires_in
        logger.info("kingdee_token_refreshed", expires_in=expires_in)
        return self._token


# Module-level singleton (D-10)
kingdee_token_manager = KingdeeTokenManager()
