"""Kingdee webhook callback endpoint.

Receives BOS event pushes from Kingdee, verifies HMAC signature,
and delegates processing to webhook_service.
"""

import structlog
from fastapi import APIRouter, Header, Request, Response

from app.auth.webhook import verify_webhook_signature
from app.services.webhook_service import process_webhook_event

logger = structlog.get_logger("app.routers.webhook")

webhook_router = APIRouter(
    prefix="/api/kingdee",
    tags=["webhook"],
)


@webhook_router.post("/webhook")
async def kingdee_webhook(
    request: Request,
    x_kd_timestamp: str = Header(""),
    x_kd_nonce: str = Header(""),
    x_kd_signature: str = Header(""),
) -> Response:
    """Handle Kingdee BOS event webhook callback.

    Verifies HMAC-SHA256 signature, then processes the event:
    extract id → query Kingdee → reverse transform → write back to YiDa.
    """
    body = await request.body()

    # Verify signature if webhook secret is configured.
    if x_kd_signature:
        if not verify_webhook_signature(
            timestamp=x_kd_timestamp,
            nonce=x_kd_nonce,
            body=body,
            signature=x_kd_signature,
        ):
            logger.warning("webhook_signature_invalid")
            return Response(
                content='{"success":false,"error":"Invalid signature"}',
                status_code=401,
                media_type="application/json",
            )

    # Parse event data.
    try:
        event_data = await request.json()
    except Exception:
        logger.warning("webhook_invalid_json")
        return Response(
            content='{"success":false,"error":"Invalid JSON"}',
            status_code=400,
            media_type="application/json",
        )

    # Process the event.
    result = await process_webhook_event(event_data)

    status_code = 200 if result.get("success") else 400
    import json
    return Response(
        content=json.dumps(result, ensure_ascii=False),
        status_code=status_code,
        media_type="application/json",
    )
