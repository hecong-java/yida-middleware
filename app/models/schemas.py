"""Pydantic request/response models for the purchase order sync endpoint."""

from typing import Optional

from pydantic import BaseModel, Field


class SyncPurchaseOrderRequest(BaseModel):
    """Sync request with optional schemeId for DB-driven config.

    When schemeId is provided, YiDa params (appType, formUuid, systemToken,
    userId) are loaded from the database scheme config and the request body
    fields become optional. When schemeId is absent, all YiDa params are
    required for backward compatibility.
    """

    schemeId: Optional[str] = Field(None, description="Scheme ID for DB-driven config. If provided, YiDa params are loaded from DB.")
    appType: Optional[str] = Field(None, description="YiDa application type code (required when schemeId is absent)")
    formUuid: Optional[str] = Field(None, description="YiDa form unique identifier (required when schemeId is absent)")
    formInstanceIdList: list[str] = Field(
        ...,
        min_length=1,
        description="List of form instance IDs to query",
    )
    systemToken: Optional[str] = Field(None, description="YiDa application system token (required when schemeId is absent)")
    userId: Optional[str] = Field(None, description="Operator user ID for YiDa API (required when schemeId is absent)")


class SyncPurchaseOrderResponse(BaseModel):
    """Per D-12: flat response with success/error/data."""

    success: bool
    error: Optional[str] = None
    data: Optional[dict] = None
