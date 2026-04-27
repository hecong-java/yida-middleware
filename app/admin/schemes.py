"""Admin scheme CRUD endpoints and field mapping management.

Provides list, create, get, update, delete for schemes,
plus get/update for field mappings on a specific scheme.
All endpoints require JWT authentication via verify_admin_token.
"""

import uuid
from datetime import datetime, timezone

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import verify_admin_token
from app.db.engine import get_db
from app.db.models import Scheme, SchemeStep, KingdeeFieldCatalog
from app.services.yida_service import fetch_form_components, fetch_form_instances

schemes_router = APIRouter()

logger = structlog.get_logger("app.admin.schemes")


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
    header_mapping: dict = Field(default_factory=dict)
    entry_mapping: dict = Field(default_factory=dict)
    constant_fields: dict = Field(default_factory=dict)
    entry_constant_fields: dict = Field(default_factory=dict)
    entry_org_fields: list = Field(default_factory=list)
    subform_component_id: str = ""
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


class StepConfig(BaseModel):
    id: str | None = None
    step_order: int = 1
    name: str = ""
    trigger_type: str = "yida_trigger"
    target_type: str = "kingdee_api"
    target_api_path: str = ""
    field_mapping: dict = Field(default_factory=dict)
    response_mapping: dict = Field(default_factory=dict)
    constant_fields: dict = Field(default_factory=dict)
    retry_count: int = 3
    timeout_seconds: int = 30
    subform_component_id: str = ""
    entry_id_yida_field: str = ""


class StepsBatchUpdate(BaseModel):
    steps: list[StepConfig]


class PreviewMappingRequest(BaseModel):
    step_index: int = 0
    form_instance_id: str = ""


class TestFlowRequest(BaseModel):
    form_instance_id: str = ""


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
        "form_components": scheme.form_components or {},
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


# --- Phase 6 endpoints: component sync, step management, preview/test, field catalog ---


@schemes_router.post("/schemes/{scheme_id}/sync-components")
async def sync_components(
    scheme_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Fetch YiDa form component definitions and cache in DB.

    Per D-02, D-04: incremental merge preserving existing mappings,
    marking removed fields with _removed flag.
    """
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail="方案不存在")

    try:
        components = await fetch_form_components(
            formUuid=scheme.yida_form_uuid,
            appType=scheme.yida_app_type,
            systemToken=scheme.yida_system_token,
            userId=scheme.yida_user_id,
        )
    except Exception as exc:
        logger.error("sync_components_failed", scheme_id=scheme_id, error=str(exc))
        raise HTTPException(status_code=500, detail="组件同步失败，请查看服务日志")

    if not components:
        raise HTTPException(status_code=500, detail="组件同步失败：未返回组件数据")

    # D-04: Incremental merge -- preserve existing mappings, mark removed fields
    existing = scheme.form_components or {}
    existing_ids = (
        {c.get("componentId") for c in existing.get("components", []) if isinstance(c, dict)}
        if isinstance(existing, dict) and "components" in existing
        else set()
    )
    new_ids = {c.get("componentId") for c in components if isinstance(c, dict)}

    merged = []
    for comp in components:
        if isinstance(comp, dict):
            merged.append(comp)

    # Add fields that were in old but not in new (mark as _removed)
    if isinstance(existing, dict) and "components" in existing:
        for old_comp in existing.get("components", []):
            if isinstance(old_comp, dict) and old_comp.get("componentId") not in new_ids:
                old_comp["_removed"] = True
                merged.append(old_comp)

    scheme.form_components = {
        "components": merged,
        "synced_at": datetime.now(timezone.utc).isoformat(),
    }
    scheme.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(scheme)

    return {
        "success": True,
        "component_count": len(merged),
        "form_components": scheme.form_components,
    }


@schemes_router.get("/schemes/{scheme_id}/components")
async def get_components(
    scheme_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Return cached component definitions for a scheme."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail="方案不存在")
    return scheme.form_components or {}


@schemes_router.get("/schemes/{scheme_id}/steps")
async def get_steps(
    scheme_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Return all steps for a scheme ordered by step_order."""
    result = await db.execute(
        select(SchemeStep)
        .where(SchemeStep.scheme_id == scheme_id)
        .order_by(SchemeStep.step_order)
    )
    steps = result.scalars().all()
    return [
        {
            "id": s.id,
            "scheme_id": s.scheme_id,
            "step_order": s.step_order,
            "name": s.name,
            "trigger_type": s.trigger_type,
            "target_type": s.target_type,
            "target_api_path": s.target_api_path,
            "field_mapping": s.field_mapping,
            "response_mapping": s.response_mapping,
            "constant_fields": s.constant_fields,
            "retry_count": s.retry_count,
            "timeout_seconds": s.timeout_seconds,
            "subform_component_id": s.subform_component_id,
            "entry_id_yida_field": s.entry_id_yida_field,
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "updated_at": s.updated_at.isoformat() if s.updated_at else None,
        }
        for s in steps
    ]


@schemes_router.put("/schemes/{scheme_id}/steps")
async def update_steps(
    scheme_id: str,
    body: StepsBatchUpdate,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Batch save/update steps for a scheme. Replaces all existing steps.

    Per D-31: batch update with delete-and-recreate for simplicity.
    """
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail="方案不存在")

    # Delete existing steps
    existing = await db.execute(
        select(SchemeStep).where(SchemeStep.scheme_id == scheme_id)
    )
    for old_step in existing.scalars().all():
        await db.delete(old_step)
    await db.flush()

    # Create new steps
    for step_data in body.steps:
        step_id = step_data.id or str(uuid.uuid4())
        step = SchemeStep(
            id=step_id,
            scheme_id=scheme_id,
            step_order=step_data.step_order,
            name=step_data.name,
            trigger_type=step_data.trigger_type,
            target_type=step_data.target_type,
            target_api_path=step_data.target_api_path,
            field_mapping=step_data.field_mapping,
            response_mapping=step_data.response_mapping,
            constant_fields=step_data.constant_fields,
            retry_count=step_data.retry_count,
            timeout_seconds=step_data.timeout_seconds,
            subform_component_id=step_data.subform_component_id,
            entry_id_yida_field=step_data.entry_id_yida_field,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(step)

    scheme.updated_at = datetime.now(timezone.utc)
    await db.flush()
    return {"success": True, "step_count": len(body.steps)}


@schemes_router.post("/schemes/{scheme_id}/preview-mapping")
async def preview_mapping(
    scheme_id: str,
    body: PreviewMappingRequest,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Run single-step test with real data. Per D-30, D-31, D-32.

    Does not persist results (T-06-09: no side effects).
    """
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail="方案不存在")

    steps_result = await db.execute(
        select(SchemeStep).where(SchemeStep.scheme_id == scheme_id).order_by(SchemeStep.step_order)
    )
    steps = steps_result.scalars().all()
    step_idx = body.step_index
    if step_idx >= len(steps):
        raise HTTPException(status_code=400, detail="步骤索引超出范围")

    step = steps[step_idx]

    # Fetch a real instance for preview if formInstanceIdList provided
    instance_id = body.form_instance_id
    trigger_data = {}
    if instance_id:
        try:
            instances = await fetch_form_instances(
                appType=scheme.yida_app_type,
                formUuid=scheme.yida_form_uuid,
                formInstanceIdList=[instance_id],
                systemToken=scheme.yida_system_token,
                userId=scheme.yida_user_id,
            )
            if instances:
                trigger_data = instances[0]
        except Exception as exc:
            return {"success": False, "error": f"获取宜搭数据失败：{exc}"}

    scheme_config = {
        "yida_app_type": scheme.yida_app_type,
        "yida_form_uuid": scheme.yida_form_uuid,
        "yida_system_token": scheme.yida_system_token,
        "yida_user_id": scheme.yida_user_id,
        "form_components": scheme.form_components or {},
    }

    from app.services.step_executor import execute_single_step
    context = {"trigger": trigger_data}
    result = await execute_single_step(step, trigger_data, context, scheme_config, dry_run=True)
    return result


@schemes_router.post("/schemes/{scheme_id}/test-flow")
async def test_flow(
    scheme_id: str,
    body: TestFlowRequest,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Run full chain test with real data. Per D-30.

    Does not persist results (T-06-09: no side effects).
    """
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail="方案不存在")

    steps_result = await db.execute(
        select(SchemeStep).where(SchemeStep.scheme_id == scheme_id).order_by(SchemeStep.step_order)
    )
    steps = steps_result.scalars().all()
    if not steps:
        raise HTTPException(status_code=400, detail="方案没有配置步骤")

    instance_id = body.form_instance_id
    trigger_data = {}
    if instance_id:
        try:
            instances = await fetch_form_instances(
                appType=scheme.yida_app_type,
                formUuid=scheme.yida_form_uuid,
                formInstanceIdList=[instance_id],
                systemToken=scheme.yida_system_token,
                userId=scheme.yida_user_id,
            )
            if instances:
                trigger_data = instances[0]
        except Exception as exc:
            return {"success": False, "error": f"获取宜搭数据失败：{exc}"}

    scheme_config = {
        "yida_app_type": scheme.yida_app_type,
        "yida_form_uuid": scheme.yida_form_uuid,
        "yida_system_token": scheme.yida_system_token,
        "yida_user_id": scheme.yida_user_id,
        "form_components": scheme.form_components or {},
    }

    from app.services.step_executor import execute_step_chain
    result = await execute_step_chain(steps, trigger_data, scheme_config, dry_run=True)
    return result


@schemes_router.get("/kingdee-fields")
async def get_kingdee_fields(
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Return Kingdee field catalog for AutoComplete. Per D-14."""
    result = await db.execute(select(KingdeeFieldCatalog))
    fields = result.scalars().all()
    return [
        {
            "field_name": f.field_name,
            "label": f.label,
            "category": f.category,
            "field_type": f.field_type,
            "is_required": f.is_required,
            "is_constant": f.is_constant,
            "default_value": f.default_value,
            "description": f.description,
        }
        for f in fields
    ]
