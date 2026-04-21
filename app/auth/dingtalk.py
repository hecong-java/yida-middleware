"""DingTalk access_token lifecycle manager for YiDa OpenAPI calls."""

import asyncio
import time
from typing import Optional

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger("app.auth.dingtalk")


class DingTalkTokenManager:
    """Manages DingTalk access_token with lazy-load, passive refresh, lock protection.

    Uses the new unified API: POST /v1.0/oauth2/accessToken.
    Response fields are camelCase: accessToken, expireIn.
    """

    REFRESH_MARGIN_SECONDS = 600  # 10 minutes (same pattern as Kingdee, D-07)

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

    async def _fetch_token(self) -> str:
        """Call DingTalk unified token API. WARNING on failure per D-05."""
        url = f"{settings.YIDA_HOST}/v1.0/oauth2/accessToken"
        body = {
            "appKey": settings.DINGTALK_APP_KEY,
            "appSecret": settings.DINGTALK_APP_SECRET,
            "grant_type": "client_credentials",
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=body)
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            logger.warning("dingtalk_token_fetch_failed", error=str(exc))
            raise

        # Note: camelCase field names from new API (Pitfall 2 in research)
        self._token = data["accessToken"]
        expires_in = data.get("expireIn", 7200)
        self._expires_at = time.monotonic() + expires_in
        logger.info("dingtalk_token_refreshed", expires_in=expires_in)
        return self._token


# Module-level singleton
dingtalk_token_manager = DingTalkTokenManager()
