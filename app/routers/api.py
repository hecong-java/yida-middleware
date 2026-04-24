import asyncio
import time

import structlog
from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.api_key import verify_api_key
from app.db.engine import get_db
from app.db.models import Scheme, SyncLog
from app.models.schemas import SyncPurchaseOrderRequest, SyncPurchaseOrderResponse
from app.services.alert_service import send_sync_failure_alert
from app.services.idempotency import check_idempotency, store_idempotency_response
from app.services.kingdee_service import create_purchase_order
from app.services.transform import build_kingdee_payload
from app.services.yida_service import fetch_form_instances

logger = structlog.get_logger("app.routers.api")

router = APIRouter(
    prefix="/api",
    dependencies=[Depends(verify_api_key)],
    tags=["api"],
)


@router.post("/purchase-order/sync", response_model=SyncPurchaseOrderResponse)
async def sync_purchase_order(
    request: SyncPurchaseOrderRequest,
    db: AsyncSession = Depends(get_db),
) -> SyncPurchaseOrderResponse:
    """Receive YiDa trigger, query form data, transform to Kingdee format, submit.

    When schemeId is provided, loads configuration from the database.
    Otherwise falls back to request body params (backward compat).
    Pipeline: YiDa batchGet -> field mapping -> Kingdee purchase order API.
    Includes idempotency check, DB logging, and failure alerting.
    """
    # Parse instance IDs from comma-separated string.
    instance_ids = [s.strip() for s in request.formInstanceIdList.split(",") if s.strip()]

    # Load scheme config from DB or fall back to request body params.
    scheme = None
    if request.schemeId:
        result = await db.execute(
            select(Scheme).where(Scheme.id == request.schemeId, Scheme.is_active == True)
        )
        scheme = result.scalar_one_or_none()
        if not scheme:
            return SyncPurchaseOrderResponse(
                success=False, error=f"Scheme '{request.schemeId}' not found or inactive"
            )
        app_type = scheme.yida_app_type
        form_uuid = scheme.yida_form_uuid
        system_token = scheme.yida_system_token
        user_id = scheme.yida_user_id
    else:
        # Backward compat: validate required params.
        if not all([request.appType, request.formUuid, request.systemToken, request.userId]):
            return SyncPurchaseOrderResponse(
                success=False,
                error="When schemeId is absent, appType, formUuid, systemToken, userId are required",
            )
        app_type = request.appType
        form_uuid = request.formUuid
        system_token = request.systemToken
        user_id = request.userId

    logger.info(
        "sync_purchase_order_start",
        schemeId=request.schemeId,
        formUuid=form_uuid,
        instanceCount=len(instance_ids),
    )

    # Check idempotency -- return cached response if duplicate.
    if request.schemeId:
        cached = await check_idempotency(request.schemeId, instance_ids)
        if cached:
            logger.info("sync_purchase_order_idempotent_replay", schemeId=request.schemeId)
            log_entry = SyncLog(
                scheme_id=request.schemeId,
                status="success",
                form_instance_ids=request.formInstanceIdList,
                error_message="",
                duration_ms=0,
                is_replay=True,
            )
            db.add(log_entry)
            await db.flush()
            response = SyncPurchaseOrderResponse(
                success=cached.get("success", True),
                data=cached.get("data"),
                error=cached.get("error"),
            )
            return Response(
                content=response.model_dump_json(),
                media_type="application/json",
                headers={"X-Idempotent-Replay": "true"},
            )

    # Process sync with timing.
    start_time = time.monotonic()
    try:
        # Step 1: Fetch form instances from YiDa.
        instances = await fetch_form_instances(
            appType=app_type,
            formUuid=form_uuid,
            formInstanceIdList=instance_ids,
            systemToken=system_token,
            userId=user_id,
        )

        # Step 2: Transform to Kingdee payload.
        if request.schemeId and scheme:
            payload = build_kingdee_payload(
                instances,
                header_mapping=scheme.header_mapping,
                entry_mapping=scheme.entry_mapping,
                constant_fields=scheme.constant_fields,
                entry_constant_fields=scheme.entry_constant_fields,
                entry_org_fields=scheme.entry_org_fields,
                subform_component_id=scheme.subform_component_id,
                entry_id_yida_field=scheme.entry_id_yida_field,
                org_number=scheme.org_number,
            )
        else:
            payload = build_kingdee_payload(instances)

        # Step 3: Submit to Kingdee.
        result = await create_purchase_order(payload)
        duration_ms = int((time.monotonic() - start_time) * 1000)

        # Log to database.
        log_status = "success" if result["success"] else "failed"
        log_entry = SyncLog(
            scheme_id=request.schemeId or "",
            status=log_status,
            form_instance_ids=request.formInstanceIdList,
            request_params={
                "schemeId": request.schemeId,
                "formInstanceIdList": request.formInstanceIdList,
            },
            kingdee_response=result.get("data"),
            error_message=result.get("error", ""),
            duration_ms=duration_ms,
        )
        db.add(log_entry)

        # Store idempotency response for future duplicate detection.
        if request.schemeId:
            await store_idempotency_response(
                request.schemeId,
                instance_ids,
                {
                    "success": result["success"],
                    "data": result.get("data"),
                    "error": result.get("error"),
                },
            )

        # Fire alert on failure (fire-and-forget).
        if not result["success"] and request.schemeId:
            scheme_name = scheme.name if scheme else request.schemeId
            asyncio.create_task(
                send_sync_failure_alert(
                    request.schemeId, scheme_name, result.get("error", "Unknown error")
                )
            )

        logger.info(
            "sync_purchase_order_done",
            success=result["success"],
            duration_ms=duration_ms,
        )

        return SyncPurchaseOrderResponse(
            success=result["success"],
            data=result.get("data"),
            error=result.get("error"),
        )

    except Exception as exc:
        duration_ms = int((time.monotonic() - start_time) * 1000)
        error_msg = str(exc)
        logger.error("sync_purchase_order_error", error=error_msg, duration_ms=duration_ms)

        # Log error to database.
        log_entry = SyncLog(
            scheme_id=request.schemeId or "",
            status="error",
            form_instance_ids=request.formInstanceIdList,
            request_params={
                "schemeId": request.schemeId,
                "formInstanceIdList": request.formInstanceIdList,
            },
            error_message=error_msg,
            duration_ms=duration_ms,
        )
        db.add(log_entry)

        # Fire alert.
        if request.schemeId:
            scheme_name = scheme.name if scheme else request.schemeId
            asyncio.create_task(
                send_sync_failure_alert(request.schemeId, scheme_name, error_msg)
            )

        return SyncPurchaseOrderResponse(success=False, error=error_msg)
