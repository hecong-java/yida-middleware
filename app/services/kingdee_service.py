"""Generic Kingdee K3 Cloud API service.

Provides call_kingdee_api() — a unified function for all Kingdee API calls
with configurable paths, token retry, and structured response handling.
"""

import httpx
import structlog

from app.auth.kingdee import kingdee_token_manager
from app.core.config import settings

logger = structlog.get_logger("app.services.kingdee")

# Token-related error substrings returned by Kingdee in HTTP 200 body
_TOKEN_EXPIRED_MARKERS = ("token已过期", "AccessToken认证不通过", "token is expired", "access_token invalid")


def _is_token_expired_error(data: dict | str) -> bool:
    """Check if Kingdee response body indicates an expired/invalid token."""
    msg = data if isinstance(data, str) else str(data)
    return any(marker in msg for marker in _TOKEN_EXPIRED_MARKERS)


def _build_headers(token: str) -> dict:
    """Build common Kingdee API request headers."""
    return {
        "accesstoken": token,
        "X-KDApi-AppID": "NEIBU",
        "x-acgw-identity": settings.KINGDEE_IDENTITY,
        "Content-Type": "application/json",
    }


async def call_kingdee_api(
    api_path: str,
    payload: dict,
    method: str = "POST",
    extra_headers: dict | None = None,
    timeout: int = 30,
) -> dict:
    """Generic Kingdee API caller with token retry.

    Args:
        api_path: Relative API path (e.g. "pm/pm_purorderbill/add-YIDA").
                  Leading slashes are stripped automatically.
        payload: JSON request body.
        method: HTTP method, default "POST".
        extra_headers: Additional headers to merge into common headers.
        timeout: Request timeout in seconds, default 30.

    Returns:
        Unified dict {success: bool, data: Any, error: str|None, status_code: int}.
    """
    token = await kingdee_token_manager.get_token()
    headers = _build_headers(token)
    if extra_headers:
        headers.update(extra_headers)

    # Strip leading slash, concatenate with prefix
    clean_path = api_path.lstrip("/")
    url = f"{settings.KINGDEE_HOST}{settings.KINGDEE_API_PREFIX}{clean_path}"

    logger.info("kingdee_api_call", url=url, method=method, path=api_path)

    async with httpx.AsyncClient(timeout=float(timeout)) as client:
        response = await client.request(method, url, headers=headers, json=payload)

        # Token retry logic
        need_retry = response.status_code == 401
        if not need_retry and response.status_code == 200:
            data = response.json()
            if _is_token_expired_error(data):
                need_retry = True

        if need_retry:
            logger.warning("kingdee_token_expired_retry", action="force_refresh")
            new_token = await kingdee_token_manager.force_refresh()
            headers["accesstoken"] = new_token
            response = await client.request(method, url, headers=headers, json=payload)

    # Log full URL in result
    if response.status_code != 200:
        error_msg = f"HTTP {response.status_code}: {response.text}"
        logger.error("kingdee_api_error", url=url, status=response.status_code)
        return {"success": False, "error": error_msg, "data": None, "status_code": response.status_code}

    data = response.json()
    if data.get("status") is True:
        logger.info("kingdee_api_success", url=url)
        return {"success": True, "data": data, "error": None, "status_code": 200}
    else:
        error_msg = str(data.get("message", data.get("msg", str(data))))
        logger.error("kingdee_api_failed", url=url, error=error_msg)
        return {"success": False, "error": error_msg, "data": data, "status_code": 200}
