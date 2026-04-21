import structlog
from fastapi import APIRouter, Depends

from app.auth.api_key import verify_api_key
from app.models.schemas import SyncPurchaseOrderRequest, SyncPurchaseOrderResponse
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
async def sync_purchase_order(request: SyncPurchaseOrderRequest) -> SyncPurchaseOrderResponse:
    """Receive YiDa trigger, query form data, transform to Kingdee format, submit.

    Pipeline: YiDa batchGet -> field mapping -> Kingdee purchase order API.
    Fail-fast on any error (per D-08).
    """
    logger.info(
        "sync_purchase_order_start",
        formUuid=request.formUuid,
        instanceCount=len(request.formInstanceIdList),
    )

    try:
        # Step 1: Fetch form instances from YiDa.
        instances = await fetch_form_instances(
            appType=request.appType,
            formUuid=request.formUuid,
            formInstanceIdList=request.formInstanceIdList,
            systemToken=request.systemToken,
            userId=request.userId,
        )

        # Step 2: Transform to Kingdee payload.
        payload = build_kingdee_payload(instances)

        # Step 3: Submit to Kingdee.
        result = await create_purchase_order(payload)

        logger.info(
            "sync_purchase_order_done",
            success=result["success"],
        )

        return SyncPurchaseOrderResponse(
            success=result["success"],
            data=result.get("data"),
            error=result.get("error"),
        )

    except (ValueError, KeyError) as exc:
        logger.warning("sync_purchase_order_validation_error", error=str(exc))
        return SyncPurchaseOrderResponse(success=False, error=str(exc))
    except Exception as exc:
        logger.error("sync_purchase_order_error", error=str(exc))
        return SyncPurchaseOrderResponse(success=False, error=str(exc))
