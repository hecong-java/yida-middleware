"""Pydantic request/response models for the purchase order sync endpoint."""

from typing import Optional

from pydantic import BaseModel, Field


class SyncPurchaseOrderRequest(BaseModel):
    """Per D-01: all 5 YiDa batchGet params from request body."""

    appType: str = Field(..., description="YiDa application type code, e.g. APP_X8XXXXXX")
    formUuid: str = Field(..., description="YiDa form unique identifier, e.g. FORM-XXXXXX")
    formInstanceIdList: list[str] = Field(
        ...,
        min_length=1,
        max_length=100,
        description="List of form instance IDs to query (1-100 per D-02)",
    )
    systemToken: str = Field(..., description="YiDa application system token")
    userId: str = Field(..., description="Operator user ID for YiDa API")


class SyncPurchaseOrderResponse(BaseModel):
    """Per D-12: flat response with success/error/data."""

    success: bool
    error: Optional[str] = None
    data: Optional[dict] = None
