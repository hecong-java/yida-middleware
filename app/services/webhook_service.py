"""Kingdee webhook event processing orchestrator.

Handles: extract id/billno → query Kingdee → reverse transform → write back to YiDa.
"""

import json

import structlog
from sqlalchemy import select

from app.core.config import settings
from app.db.engine import AsyncSessionLocal
from app.db.models import SyncLog, SchemeStep
from app.services.kingdee_service import call_kingdee_api
from app.services.transform import reverse_transform_to_yida
from app.services.yida_service import writeback_kingdee_changes

logger = structlog.get_logger("app.services.webhook")

# Default Kingdee query API path (fallback when no matching step found)
_DEFAULT_QUERY_PATH = "pm/pm_purorderbill/YIDA_CGDD_CX"


async def _resolve_webhook_query_path() -> str:
    """Resolve the Kingdee query API path from step configuration.

    Per D-04: webhook queries use step-configured paths. Look up schemes
    that have steps with trigger_type='kingdee_webhook' and use their
    target_api_path. Fall back to default only when no matching step found.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(SchemeStep)
            .where(SchemeStep.trigger_type == "kingdee_webhook")
            .where(SchemeStep.target_api_path != "")
            .limit(1)
        )
        step = result.scalar_one_or_none()

    if step and step.target_api_path:
        logger.info("webhook_path_from_step", target_api_path=step.target_api_path, step_name=step.name)
        return step.target_api_path

    logger.warning(
        "webhook_no_matching_step_using_default",
        default_path=_DEFAULT_QUERY_PATH,
        hint="No scheme step with trigger_type='kingdee_webhook' and non-empty target_api_path found",
    )
    return _DEFAULT_QUERY_PATH


def _extract_identifiers(event_data: dict) -> tuple[str, str]:
    """Extract order identifiers from Kingdee BOS event push."""
    billno = ""
    order_id = ""

    raw_data = event_data.get("data")

    parsed_data = None
    if isinstance(raw_data, str):
        try:
            parsed_data = json.loads(raw_data)
        except (json.JSONDecodeError, ValueError):
            logger.warning("webhook_data_not_json_string", data=raw_data[:200])
    elif isinstance(raw_data, dict):
        parsed_data = raw_data

    if isinstance(parsed_data, dict):
        val = parsed_data.get("id")
        if val is not None:
            order_id = str(val).strip()

        for key in ("billno", "number", "FBillNo", "fnumber"):
            val = parsed_data.get(key)
            if val and isinstance(val, str):
                billno = val.strip()
                break

    if not billno:
        for key in ("billno", "number", "FBillNo"):
            val = event_data.get(key)
            if val and isinstance(val, str):
                billno = val.strip()
                break

    logger.info("webhook_identifiers", billno=billno, order_id=order_id)
    return billno, order_id


async def _lookup_form_instance_id(billno: str) -> str | None:
    """Look up the YiDa formInstanceId from a previous sync log by billno."""
    if not billno:
        return None

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(SyncLog)
            .where(SyncLog.status == "success")
            .order_by(SyncLog.created_at.desc())
            .limit(20)
        )
        logs = result.scalars().all()

    for log in logs:
        resp = log.kingdee_response or {}
        resp_data = resp.get("data", {})
        if isinstance(resp_data, dict):
            resp_result = resp_data.get("result", [])
            if isinstance(resp_result, list):
                for item in resp_result:
                    if item.get("billno") == billno or item.get("number") == billno:
                        try:
                            ids = json.loads(log.form_instance_ids) if log.form_instance_ids else []
                        except (json.JSONDecodeError, ValueError):
                            ids = []
                        if ids:
                            logger.info(
                                "webhook_found_form_instance",
                                billno=billno,
                                formInstanceId=ids[0],
                            )
                            return ids[0]

    logger.warning("webhook_form_instance_not_found_in_db", billno=billno)
    return None


async def process_webhook_event(event_data: dict) -> dict:
    """Process a Kingdee webhook event end-to-end."""
    logger.info("webhook_event_data", data=event_data)

    # Step 1: Extract identifiers.
    billno, order_id = _extract_identifiers(event_data)
    if not billno and not order_id:
        logger.warning("webhook_no_identifiers", event_keys=list(event_data.keys()))
        return {"success": False, "error": "Could not extract billno or order ID from event data"}

    # Step 2: Query Kingdee for full order data.
    # D-04: Resolve query path from step configuration (kingdee_webhook trigger type)
    query_api_path = await _resolve_webhook_query_path()

    query_result = None
    try:
        if billno:
            logger.info("webhook_query_by_billno", billno=billno, api_path=query_api_path)
            result = await call_kingdee_api(
                api_path=query_api_path,
                payload={"data": {"billno": billno}, "pageNo": 1, "pageSize": 10},
            )
            if result.get("success"):
                query_data = result.get("data", {}).get("data")
                query_result = query_data if query_data else None
        if not query_result and order_id:
            logger.info("webhook_query_by_id", order_id=order_id, api_path=query_api_path)
            result = await call_kingdee_api(
                api_path=query_api_path,
                payload={"data": {"id": order_id}, "pageNo": 1, "pageSize": 10},
            )
            if result.get("success"):
                query_data = result.get("data", {}).get("data")
                query_result = query_data if query_data else None
    except Exception as exc:
        logger.error("webhook_kingdee_query_failed", billno=billno, order_id=order_id, error=str(exc))
        return {"success": False, "error": f"Kingdee query failed: {exc}"}

    if not query_result:
        logger.warning("webhook_order_not_found", billno=billno, order_id=order_id)
        return {"success": False, "error": "Purchase order not found in Kingdee"}

    rows = query_result.get("rows", [])
    if not rows:
        logger.warning("webhook_empty_rows", billno=billno)
        return {"success": False, "error": "No rows returned from Kingdee query"}

    if not billno:
        billno = rows[0].get("billno", "")
        logger.info("webhook_billno_from_query", billno=billno)

    # Step 3: Reverse transform Kingdee → YiDa.
    try:
        form_data = reverse_transform_to_yida(rows[0])
    except Exception as exc:
        logger.error("webhook_transform_failed", billno=billno, error=str(exc))
        return {"success": False, "error": f"Transform failed: {exc}"}

    # Step 4: Only write back orders created via API.
    billcretype = str(rows[0].get("billcretype", ""))
    if billcretype != "1":
        logger.info("webhook_skipped_not_api_created", billno=billno, billcretype=billcretype)
        return {"success": True, "message": f"Skipped: not an API-created order ({billcretype})"}

    # Step 5: Look up formInstanceId from sync log.
    form_instance_id = await _lookup_form_instance_id(billno)

    # Step 6: Write back to YiDa.
    try:
        await writeback_kingdee_changes(
            billno=billno,
            form_data=form_data,
            appType=settings.YIDA_APP_TYPE,
            formUuid=settings.YIDA_FORM_UUID,
            systemToken=settings.YIDA_SYSTEM_TOKEN,
            userId=settings.YIDA_USER_ID,
            formInstanceId=form_instance_id,
        )
    except Exception as exc:
        logger.error("webhook_yida_writeback_failed", billno=billno, error=str(exc))
        return {"success": False, "error": f"YiDa writeback failed: {exc}"}

    logger.info("webhook_processed_successfully", billno=billno)
    return {"success": True, "message": f"Webhook processed for {billno}"}
