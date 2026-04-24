"""DingTalk webhook alert service with failure aggregation.

Sends Markdown-formatted alert messages to a DingTalk group robot
when sync operations fail. Aggregates failures per scheme within a
configurable time window so that one alert covers multiple failures
rather than sending one per failure.

Design notes:
- Fire-and-forget: called via ``asyncio.create_task`` from the sync pipeline.
  All exceptions are caught and logged; this service must never break the
  sync flow.
- Creates its own ``AsyncSession`` (not injected via FastAPI Depends) because
  it runs outside the request lifecycle.
- Respects threat model T-05-10: webhook URLs are never logged in full.
"""

import base64
import hashlib
import hmac
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

import httpx
import structlog
from sqlalchemy import func, select, and_

from app.db.engine import AsyncSessionLocal
from app.db.models import AlertConfig, SyncLog

logger = structlog.get_logger("app.services.alert")


# ---------------------------------------------------------------------------
# DingTalk webhook helpers
# ---------------------------------------------------------------------------

def _sign_dingtalk_webhook(webhook_url: str, secret: str) -> str:
    """Sign a DingTalk robot webhook URL with HMAC-SHA256.

    DingTalk custom robots require the ``timestamp`` and ``sign`` query
    parameters when a secret is configured.  The signing algorithm is::

        string_to_sign = f"{timestamp_ms}\\n{secret}"
        sign = base64(urlsafe_b64encode(hmac_sha256(secret, string_to_sign)))
    """
    timestamp = str(round(time.time() * 1000))
    string_to_sign = f"{timestamp}\n{secret}"
    hmac_code = hmac.new(
        secret.encode("utf-8"),
        string_to_sign.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
    return f"{webhook_url}&timestamp={timestamp}&sign={sign}"


async def _send_dingtalk_markdown(
    webhook_url: str,
    secret: str,
    title: str,
    text: str,
) -> bool:
    """Send a Markdown message to the DingTalk group robot.

    Returns ``True`` on success, ``False`` on any failure.
    """
    try:
        signed_url = _sign_dingtalk_webhook(webhook_url, secret)
        payload = {
            "msgtype": "markdown",
            "markdown": {"title": title, "text": text},
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(signed_url, json=payload)
            body = resp.json()
            if resp.status_code == 200 and body.get("errcode") == 0:
                logger.info("dingtalk_alert_sent", title=title)
                return True
            logger.warning(
                "dingtalk_alert_failed",
                status=resp.status_code,
                errcode=body.get("errcode"),
                errmsg=body.get("errmsg"),
            )
            return False
    except Exception:
        logger.exception("dingtalk_alert_exception")
        return False


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

async def send_sync_failure_alert(
    scheme_id: str,
    scheme_name: str,
    error_message: str,
) -> None:
    """Send an aggregated failure alert for a sync scheme.

    Queries the ``AlertConfig`` singleton to decide whether alerts are
    enabled, then counts recent failures within the configured
    aggregation window and posts one Markdown message.
    """
    try:
        async with AsyncSessionLocal() as session:
            # Load alert config singleton (id=1)
            result = await session.execute(
                select(AlertConfig).where(AlertConfig.id == 1)
            )
            alert_config = result.scalar_one_or_none()

            if alert_config is None or not alert_config.enabled:
                logger.debug("alert_disabled_or_no_config")
                return

            if not alert_config.webhook_url:
                logger.debug("alert_webhook_url_empty")
                return

            # Count failures within the aggregation window
            window_start = datetime.now(timezone.utc) - timedelta(
                minutes=alert_config.aggregation_window_minutes
            )
            count_result = await session.execute(
                select(func.count()).select_from(SyncLog).where(
                    and_(
                        SyncLog.scheme_id == scheme_id,
                        SyncLog.status.in_(["failed", "error"]),
                        SyncLog.created_at >= window_start,
                    )
                )
            )
            failure_count = count_result.scalar() or 0

            # Build Beijing-time timestamp for the message
            now_beijing = datetime.now(
                timezone(timedelta(hours=8))
            ).strftime("%Y-%m-%d %H:%M:%S")

            markdown_text = (
                f"### Sync Failure Alert\n"
                f"**Scheme:** {scheme_name}\n\n"
                f"**Failures in last {alert_config.aggregation_window_minutes}min:** "
                f"{failure_count}\n\n"
                f"**Latest error:** {error_message[:200]}\n\n"
                f"**Time:** {now_beijing}"
            )

            await _send_dingtalk_markdown(
                webhook_url=alert_config.webhook_url,
                secret=alert_config.secret,
                title="Sync Failure Alert",
                text=markdown_text,
            )

    except Exception:
        # Fire-and-forget: never let alert failures propagate to caller.
        logger.exception("send_sync_failure_alert_error")
