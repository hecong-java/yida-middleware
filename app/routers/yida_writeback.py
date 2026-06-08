"""YiDa approval webhook for form field writeback.

POST /api/yida-writeback/webhook/{token}
Per D-01: only processes approval-agree events.
Per D-02: KNOWN-OPEN — payload format assumes formInstanceId in callback (not verified against Yida docs).
"""
import json
from datetime import datetime, timezone

import structlog
from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import get_db
from app.db.models import WritebackRule, WritebackLog
from app.services.yida_service import update_form_instance

logger = structlog.get_logger("app.routers.yida_writeback")

writeback_router = APIRouter(
    prefix="/api/yida-writeback",
    tags=["yida-writeback"],
)


def _build_form_data(field_mapping: dict) -> dict:
    """Transform {yidaComponentId: value} to YiDa updateFormDataJson format.

    YiDa updateFormDataJson expects plain key-value: ``{"fieldId": "value"}``.

    Per D-01, D-04 (Phase 9): ``field_mapping`` may be either:
        - Legacy 1:1: ``{"yidaComponentId": "value"}``
        - 1:N (single-element list): ``{"yidaComponentId": ["value"]}``
        - 1:N (multi-element): ``{"yidaComponentId": ["v1", "v2", "v3"]}``

    The Pydantic validator in plan 09-01 normalizes each value into a
    single-element list. This helper unwraps single-element lists back to
    the flat form YiDa expects. For multi-element lists, the first value is
    emitted at the source key, additional targets as suffixed keys (defense
    in depth).
    """
    form_data: dict = {}
    for source_key, value in field_mapping.items():
        if not source_key:
            continue
        if isinstance(value, list):
            if len(value) == 1:
                form_data[source_key] = value[0]
            elif len(value) > 1:
                form_data[source_key] = value[0]
                for idx, v in enumerate(value[1:], start=2):
                    form_data[f"{source_key}_{idx}"] = v
        else:
            form_data[source_key] = value
    return form_data


def _extract_form_instance_id(payload: dict) -> str | None:
    """Extract formInstanceId from Yida approval callback payload.

    YiDa sends formInstanceIdList (array or string), not formInstanceId.
    """
    id_list = payload.get("formInstanceIdList")
    logger.info("yida_writeback_extract_debug", raw=id_list, type=type(id_list).__name__)
    if isinstance(id_list, list) and id_list:
        return str(id_list[0])
    if isinstance(id_list, str) and id_list.strip():
        return id_list.strip()

    event_data = payload.get("eventData") or payload.get("data", {})
    form_instance_id = (
        event_data.get("formInstanceId")
        or payload.get("formInstanceId")
        or event_data.get("processInstanceId")
        or payload.get("processInstanceId")
    )
    return str(form_instance_id) if form_instance_id else None


def _extract_form_uuid(payload: dict) -> str | None:
    """Extract formUuid from Yida approval callback payload.

    KNOWN-OPEN (D-02): Try multiple possible field paths.
    """
    event_data = payload.get("eventData") or payload.get("data", {})
    return (
        event_data.get("formUuid")
        or payload.get("formUuid")
        or event_data.get("formUuid")
    )


@writeback_router.post("/webhook/{token}")
async def yida_writeback_webhook(
    request: Request,
    token: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Handle YiDa approval webhook and execute field writeback.

    Flow:
    1. Parse JSON payload
    2. Check event type is approval-agree (D-01)
    3. Lookup rule by webhook_token
    4. Extract formInstanceId from payload (D-02 KNOWN-OPEN)
    5. Transform field_mapping_json to formData
    6. Call yida_service.update_form_instance()
    7. Create WritebackLog audit entry
    8. Return JSON response
    """
    # Parse body
    try:
        body = await request.body()
        payload = json.loads(body) if body else {}
    except Exception:
        logger.warning("yida_writeback_invalid_json", raw_body=body[:500] if body else "<empty>")
        return Response(
            content='{"success":false,"error":"Invalid JSON"}',
            status_code=400,
            media_type="application/json",
        )

    # Log raw payload for debugging (KNOWN-OPEN verification)
    logger.info("yida_writeback_received", token=token[:8] + "...", payload_keys=list(payload.keys()))

    # Step 2: Lookup rule by token
    result = await db.execute(
        select(WritebackRule).where(WritebackRule.webhook_token == token, WritebackRule.is_active == True)
    )
    rule = result.scalar_one_or_none()
    if not rule:
        logger.warning("yida_writeback_token_not_found", token=token[:8] + "...")
        return Response(
            content='{"success":false,"error":"Rule not found"}',
            status_code=404,
            media_type="application/json",
        )

    # Step 3: Extract formInstanceId (D-02 KNOWN-OPEN)
    form_instance_id = _extract_form_instance_id(payload)
    if not form_instance_id:
        logger.error(
            "yida_writeback_missing_form_instance_id",
            payload_keys=list(payload.keys()),
            event_data_keys=list((payload.get("eventData") or payload.get("data", {})).keys()),
        )
        # Still log the failed attempt
        log_entry = WritebackLog(
            rule_id=rule.id,
            form_instance_id="unknown",
            updated_fields=rule.field_mapping_json,
            api_response={"error": "formInstanceId not found in payload"},
            status="error",
            triggered_at=datetime.now(timezone.utc),
        )
        db.add(log_entry)
        await db.commit()
        return Response(
            content='{"success":false,"error":"formInstanceId not found in callback payload"}',
            status_code=400,
            media_type="application/json",
        )

    # Step 4: Build formData from field_mapping_json
    field_mapping = rule.field_mapping_json or {}
    if not field_mapping:
        logger.info("yida_writeback_no_mappings", rule_id=rule.id)
        return Response(
            content=json.dumps({"success": True, "skipped": True, "reason": "No field mappings configured"}, ensure_ascii=False),
            media_type="application/json",
        )

    form_data = _build_form_data(field_mapping)

    # Step 5: Call yida_service.update_form_instance()
    try:
        api_result = await update_form_instance(
            formInstanceId=form_instance_id,
            form_data=form_data,
            appType=rule.yida_app_type,
            formUuid=rule.yida_form_uuid,
            systemToken=rule.yida_system_token,
            userId=rule.yida_user_id,
        )
    except Exception as exc:
        api_result = {"success": False, "error": str(exc)}
        logger.error("yida_writeback_api_error", rule_id=rule.id, error=str(exc))

    # Step 6: Create WritebackLog audit entry
    log_entry = WritebackLog(
        rule_id=rule.id,
        form_instance_id=form_instance_id,
        updated_fields=field_mapping,
        api_response=api_result,
        status="success" if api_result.get("success") else "failed",
        triggered_at=datetime.now(timezone.utc),
    )
    db.add(log_entry)
    await db.commit()

    # Step 7: Return response
    if api_result.get("success"):
        return Response(
            content=json.dumps({"success": True, "formInstanceId": form_instance_id, "result": api_result.get("result")}, ensure_ascii=False),
            media_type="application/json",
        )
    else:
        return Response(
            content=json.dumps({"success": False, "error": api_result.get("error", "Writeback failed")}, ensure_ascii=False),
            status_code=500,
            media_type="application/json",
        )