"""Admin alert configuration and DingTalk webhook test endpoints.

Provides get/update for the AlertConfig singleton and a test
webhook endpoint that sends a DingTalk markdown message with
HMAC-SHA256 signed URL.
All endpoints require JWT authentication via verify_admin_token.
"""

import base64
import hashlib
import hmac
import time
import urllib.parse

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import verify_admin_token
from app.db.engine import get_db
from app.db.models import AlertConfig

alerts_router = APIRouter()


# --- Pydantic models ---


class AlertConfigUpdate(BaseModel):
    webhook_url: str
    secret: str
    aggregation_window_minutes: int = 5
    enabled: bool = False


def _build_signed_url(webhook_url: str, secret: str) -> str:
    """Build a DingTalk webhook URL with HMAC-SHA256 signature.

    Per DingTalk custom robot documentation:
    1. timestamp = current millisecond timestamp
    2. string_to_sign = timestamp + "\\n" + secret
    3. Sign with HMAC-SHA256, base64 encode, URL-encode
    4. Append timestamp and sign as query parameters
    """
    timestamp = str(round(time.time() * 1000))
    string_to_sign = f"{timestamp}\n{secret}"
    hmac_code = hmac.new(
        secret.encode("utf-8"),
        string_to_sign.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
    return f"{webhook_url}&timestamp={timestamp}&sign={sign}"


# --- Endpoints ---


@alerts_router.get("/alerts/config")
async def get_alert_config(
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Get the AlertConfig singleton (id=1).

    Returns empty defaults if no config row exists yet.
    """
    result = await db.execute(select(AlertConfig).where(AlertConfig.id == 1))
    config = result.scalar_one_or_none()

    if config is None:
        return {
            "webhook_url": "",
            "secret": "",
            "aggregation_window_minutes": 5,
            "enabled": False,
        }

    return {
        "webhook_url": config.webhook_url,
        "secret": config.secret,
        "aggregation_window_minutes": config.aggregation_window_minutes,
        "enabled": config.enabled,
    }


@alerts_router.put("/alerts/config")
async def update_alert_config(
    body: AlertConfigUpdate,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Update the AlertConfig singleton (upsert id=1)."""
    from datetime import datetime, timezone

    result = await db.execute(select(AlertConfig).where(AlertConfig.id == 1))
    config = result.scalar_one_or_none()

    if config is None:
        # Create new singleton
        config = AlertConfig(
            id=1,
            webhook_url=body.webhook_url,
            secret=body.secret,
            aggregation_window_minutes=body.aggregation_window_minutes,
            enabled=body.enabled,
            updated_at=datetime.now(timezone.utc),
        )
        db.add(config)
    else:
        # Update existing
        config.webhook_url = body.webhook_url
        config.secret = body.secret
        config.aggregation_window_minutes = body.aggregation_window_minutes
        config.enabled = body.enabled
        config.updated_at = datetime.now(timezone.utc)

    await db.flush()

    return {
        "webhook_url": config.webhook_url,
        "aggregation_window_minutes": config.aggregation_window_minutes,
        "enabled": config.enabled,
    }


@alerts_router.post("/alerts/test")
async def test_alert(
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Send a test DingTalk webhook message.

    Loads AlertConfig from DB, signs the webhook URL with HMAC-SHA256,
    and sends a markdown test message.
    """
    result = await db.execute(select(AlertConfig).where(AlertConfig.id == 1))
    config = result.scalar_one_or_none()

    if config is None or not config.webhook_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook URL not configured",
        )

    # Build signed URL
    signed_url = _build_signed_url(config.webhook_url, config.secret)

    # Build test markdown message
    now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
    markdown_text = (
        f"### Alert Test\n"
        f"Test message from YiDa-Kingdee Middleware\n\n"
        f"Time: {now.strftime('%Y-%m-%d %H:%M:%S UTC')}"
    )

    message = {
        "msgtype": "markdown",
        "markdown": {
            "title": "Middleware Alert Test",
            "text": markdown_text,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(signed_url, json=message)
            response_data = response.json()

        if response.status_code == 200 and response_data.get("errcode") == 0:
            return {"success": True, "message": "Test alert sent successfully"}
        else:
            return {
                "success": False,
                "message": f"DingTalk API error: {response_data}",
            }
    except httpx.HTTPError as e:
        return {
            "success": False,
            "message": f"HTTP error sending webhook: {str(e)}",
        }
