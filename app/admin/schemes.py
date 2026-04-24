"""Admin scheme CRUD endpoints and field mapping management.

Provides list, create, get, update, delete for schemes,
plus get/update for field mappings on a specific scheme.
All endpoints require JWT authentication via verify_admin_token.
"""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import verify_admin_token
from app.db.engine import get_db
from app.db.models import Scheme

schemes_router = APIRouter()


# --- Pydantic models ---


class SchemeCreate(BaseModel):
    name: str
    description: str = ""
    is_active: bool = True
    yida_app_type: str
    yida_form_uuid: str
    yida_system_token: str
    yida_user_id: str
    kingdee_api_path: str = "pm/pm_purorderbill/add"
    org_number: str
    header_mapping: dict
    entry_mapping: dict
    constant_fields: dict = Field(default_factory=dict)
    entry_constant_fields: dict = Field(default_factory=dict)
    entry_org_fields: list = Field(default_factory=list)
    subform_component_id: str
    entry_id_yida_field: str = ""


class SchemeUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_active: bool | None = None
    yida_app_type: str | None = None
    yida_form_uuid: str | None = None
    yida_system_token: str | None = None
    yida_user_id: str | None = None
    kingdee_api_path: str | None = None
    org_number: str | None = None
    header_mapping: dict | None = None
    entry_mapping: dict | None = None
    constant_fields: dict | None = None
    entry_constant_fields: dict | None = None
    entry_org_fields: list | None = None
    subform_component_id: str | None = None
    entry_id_yida_field: str | None = None


class MappingUpdate(BaseModel):
    header_mapping: dict
    entry_mapping: dict
    subform_component_id: str
    entry_id_yida_field: str


def _scheme_to_dict(scheme: Scheme) -> dict:
    """Serialize a Scheme ORM object to a response dict."""
    return {
        "id": scheme.id,
        "name": scheme.name,
        "description": scheme.description,
        "is_active": scheme.is_active,
        "yida_app_type": scheme.yida_app_type,
        "yida_form_uuid": scheme.yida_form_uuid,
        "yida_system_token": scheme.yida_system_token,
        "yida_user_id": scheme.yida_user_id,
        "kingdee_api_path": scheme.kingdee_api_path,
        "org_number": scheme.org_number,
        "header_mapping": scheme.header_mapping,
        "entry_mapping": scheme.entry_mapping,
        "constant_fields": scheme.constant_fields,
        "entry_constant_fields": scheme.entry_constant_fields,
        "entry_org_fields": scheme.entry_org_fields,
        "subform_component_id": scheme.subform_component_id,
        "entry_id_yida_field": scheme.entry_id_yida_field,
        "created_at": scheme.created_at.isoformat() if scheme.created_at else None,
        "updated_at": scheme.updated_at.isoformat() if scheme.updated_at else None,
    }


# --- Endpoints ---


@schemes_router.get("/schemes")
async def list_schemes(
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """List all schemes ordered by updated_at descending."""
    result = await db.execute(
        select(Scheme).order_by(Scheme.updated_at.desc())
    )
    schemes = result.scalars().all()
    return [_scheme_to_dict(s) for s in schemes]


@schemes_router.post("/schemes", status_code=status.HTTP_201_CREATED)
async def create_scheme(
    body: SchemeCreate,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Create a new sync scheme with auto-generated UUID."""
    now = datetime.now(timezone.utc)
    scheme = Scheme(
        id=str(uuid.uuid4()),
        created_at=now,
        updated_at=now,
        **body.model_dump(),
    )
    db.add(scheme)
    await db.flush()
    await db.refresh(scheme)
    return _scheme_to_dict(scheme)


@schemes_router.get("/schemes/{scheme_id}")
async def get_scheme(
    scheme_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Get a single scheme by ID."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="方案不存在",
        )
    return _scheme_to_dict(scheme)


@schemes_router.put("/schemes/{scheme_id}")
async def update_scheme(
    scheme_id: str,
    body: SchemeUpdate,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Update scheme fields. Only non-None fields are updated."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="方案不存在",
        )

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(scheme, field, value)
    scheme.updated_at = datetime.now(timezone.utc)

    await db.flush()
    await db.refresh(scheme)
    return _scheme_to_dict(scheme)


@schemes_router.delete("/schemes/{scheme_id}")
async def delete_scheme(
    scheme_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Delete a scheme by ID."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="方案不存在",
        )

    await db.delete(scheme)
    return {"success": True}


@schemes_router.get("/schemes/{scheme_id}/mappings")
async def get_mappings(
    scheme_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Get field mappings for a specific scheme."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="方案不存在",
        )

    return {
        "header_mapping": scheme.header_mapping,
        "entry_mapping": scheme.entry_mapping,
        "subform_component_id": scheme.subform_component_id,
        "entry_id_yida_field": scheme.entry_id_yida_field,
    }


@schemes_router.put("/schemes/{scheme_id}/mappings")
async def update_mappings(
    scheme_id: str,
    body: MappingUpdate,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Update field mappings for a specific scheme."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="方案不存在",
        )

    scheme.header_mapping = body.header_mapping
    scheme.entry_mapping = body.entry_mapping
    scheme.subform_component_id = body.subform_component_id
    scheme.entry_id_yida_field = body.entry_id_yida_field
    scheme.updated_at = datetime.now(timezone.utc)

    await db.flush()
    await db.refresh(scheme)

    return {
        "header_mapping": scheme.header_mapping,
        "entry_mapping": scheme.entry_mapping,
        "subform_component_id": scheme.subform_component_id,
        "entry_id_yida_field": scheme.entry_id_yida_field,
    }
