"""HMAC-SHA256 signature verification for Kingdee webhook callbacks."""

import hashlib
import hmac
import time

import structlog

from app.core.config import settings

logger = structlog.get_logger("app.auth.webhook")

# Maximum allowed clock skew for replay protection (5 minutes).
_MAX_SKEW_SECONDS = 300


def verify_webhook_signature(
    timestamp: str,
    nonce: str,
    body: bytes,
    signature: str,
) -> bool:
    """Verify Kingdee webhook HMAC-SHA256 signature.

    Algorithm: HMAC-SHA256(appSecret, timestamp + nonce + body)

    Args:
        timestamp: Value of x-kd-timestamp header.
        nonce: Value of x-kd-nonce header.
        body: Raw request body bytes.
        signature: Value of x-kd-signature header.

    Returns:
        True if signature is valid and timestamp is within tolerance.
    """
    secret = settings.KINGDEE_WEBHOOK_SECRET
    if not secret:
        logger.error("webhook_secret_not_configured")
        return False

    # Replay protection: reject timestamps older than 5 minutes.
    try:
        ts = int(timestamp)
    except (ValueError, TypeError):
        logger.warning("webhook_invalid_timestamp", timestamp=timestamp)
        return False

    if abs(time.time() - ts) > _MAX_SKEW_SECONDS:
        logger.warning("webhook_timestamp_expired", timestamp=ts)
        return False

    # Compute expected signature.
    message = f"{timestamp}{nonce}".encode("utf-8") + body
    expected = hmac.new(
        secret.encode("utf-8"), message, hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected, signature):
        logger.warning("webhook_signature_mismatch")
        return False

    return True
