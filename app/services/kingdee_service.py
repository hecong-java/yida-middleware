"""Kingdee K3 Cloud purchase order creation service.

Calls Kingdee pm/pm_purorderbill/add API with proper headers.
Implements 401 retry pattern with force_refresh.
"""

import httpx
import structlog

from app.auth.kingdee import kingdee_token_manager
from app.core.config import settings

logger = structlog.get_logger("app.services.kingdee")

KINGDEE_PURCHASE_ORDER_URL = (
    f"{settings.KINGDEE_HOST}/kapi/v2/pm/pm_purorderbill/add"
)


async def create_purchase_order(payload: dict) -> dict:
    """Submit a purchase order to Kingdee K3 Cloud.

    Per D-10: if Kingdee returns 401, force-refresh the token and retry once.
    Per D-11: for non-401 errors, return the Kingdee error message directly.

    Args:
        payload: The full Kingdee purchase order payload dict.

    Returns:
        Dict with ``{"success": True/False, "data": ..., "error": ...}``.

    Raises:
        httpx.HTTPStatusError: If the HTTP request fails after retry.
    """
    token = await kingdee_token_manager.get_token()

    headers = {
        "accesstoken": token,
        "X-KDApi-AppID": "NEIBU",
        "x-acgw-identity": settings.KINGDEE_IDENTITY,
        "Content-Type": "application/json",
    }

    logger.info("kingdee_purchase_order_request")

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            KINGDEE_PURCHASE_ORDER_URL, headers=headers, json=payload
        )

        # Per D-10: 401 triggers force_refresh + single retry.
        if response.status_code == 401:
            logger.warning("kingdee_401_retry", action="force_refresh")
            new_token = await kingdee_token_manager.force_refresh()
            headers["accesstoken"] = new_token
            response = await client.post(
                KINGDEE_PURCHASE_ORDER_URL, headers=headers, json=payload
            )

    # Per D-11: for non-200 responses, return error.
    if response.status_code != 200:
        error_msg = f"Kingdee API HTTP {response.status_code}: {response.text}"
        logger.error("kingdee_api_error", status=response.status_code)
        return {"success": False, "error": error_msg, "data": None}

    data = response.json()

    # Kingdee response format: {"status": true/false, ...}
    if data.get("status") is True:
        logger.info("kingdee_purchase_order_success")
        return {"success": True, "data": data, "error": None}
    else:
        error_msg = data.get("message", data.get("msg", str(data)))
        logger.error("kingdee_purchase_order_failed", error=error_msg)
        return {"success": False, "error": str(error_msg), "data": data}
