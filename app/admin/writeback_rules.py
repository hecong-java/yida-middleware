"""Admin writeback rules CRUD endpoints.

Provides list, create, get, update, delete for WritebackRule,
plus logs, sync-components, and components endpoints.
All endpoints require JWT authentication via verify_admin_token.
"""

import json
import uuid
from datetime import datetime, timezone

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import verify_admin_token
from app.admin.field_mapping_utils import normalize_field_mapping
from app.db.engine import get_db
from app.db.models import WritebackRule, WritebackLog
from app.services.yida_service import fetch_form_components

writeback_rules_router = APIRouter()

logger = structlog.get_logger("app.admin.writeback_rules")


# --- Pydantic models ---


class WritebackRuleCreate(BaseModel):
    name: str
    yida_app_type: str
    yida_form_uuid: str
    yida_system_token: str
    yida_user_id: str
    field_mapping_json: dict = Field(default_factory=dict)
    is_active: bool = True

    @field_validator("field_mapping_json", mode="before")
    @classmethod
    def _normalize_mapping(cls, v):
        return normalize_field_mapping(v)


class WritebackRuleUpdate(BaseModel):
    name: str | None = None
    yida_app_type: str | None = None
    yida_form_uuid: str | None = None
    yida_system_token: str | None = None
    yida_user_id: str | None = None
    field_mapping_json: dict | None = None
    is_active: bool | None = None

    @field_validator("field_mapping_json", mode="before")
    @classmethod
    def _normalize_mapping(cls, v):
        if v is None:
            return None
        return normalize_field_mapping(v)


def _writeback_rule_to_dict(rule: WritebackRule, log_count: int | None = None) -> dict:
    """Serialize a WritebackRule ORM object to a response dict."""
    return {
        "id": rule.id,
        "name": rule.name,
        "yida_app_type": rule.yida_app_type,
        "yida_form_uuid": rule.yida_form_uuid,
        "yida_system_token": rule.yida_system_token,
        "yida_user_id": rule.yida_user_id,
        "webhook_token": rule.webhook_token,
        "webhook_url": f"/api/yida-writeback/webhook/{rule.webhook_token}",
        "field_mapping_json": rule.field_mapping_json or {},
        "component_cache_json": rule.component_cache_json or {},
        "is_active": rule.is_active,
        "log_count": log_count if log_count is not None else 0,
        "created_at": rule.created_at.isoformat() if rule.created_at else None,
        "updated_at": rule.updated_at.isoformat() if rule.updated_at else None,
    }


def _writeback_log_to_dict(log: WritebackLog) -> dict:
    """Serialize a WritebackLog ORM object to a response dict."""
    return {
        "id": log.id,
        "rule_id": log.rule_id,
        "form_instance_id": log.form_instance_id,
        "updated_fields": log.updated_fields,
        "api_response": log.api_response,
        "status": log.status,
        "triggered_at": log.triggered_at.isoformat() if log.triggered_at else None,
    }


# --- Endpoints ---


@writeback_rules_router.get("/writeback-rules")
async def list_writeback_rules(
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """List all writeback rules ordered by updated_at descending."""
    count_subq = (
        select(func.count(WritebackLog.id))
        .where(WritebackLog.rule_id == WritebackRule.id)
        .correlate(WritebackRule)
        .scalar_subquery()
    )
    result = await db.execute(
        select(WritebackRule, count_subq.label("log_count"))
        .order_by(WritebackRule.updated_at.desc())
    )
    rows = result.all()
    return [_writeback_rule_to_dict(r, log_count=lc) for r, lc in rows]


@writeback_rules_router.post("/writeback-rules", status_code=status.HTTP_201_CREATED)
async def create_writeback_rule(
    body: WritebackRuleCreate,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Create a new writeback rule with auto-generated UUID v4 for id and webhook_token."""
    now = datetime.now(timezone.utc)
    rule = WritebackRule(
        id=str(uuid.uuid4()),
        webhook_token=str(uuid.uuid4()),
        created_at=now,
        updated_at=now,
        **body.model_dump(),
    )
    db.add(rule)
    await db.flush()
    await db.refresh(rule)
    return _writeback_rule_to_dict(rule)


@writeback_rules_router.get("/writeback-rules/{rule_id}")
async def get_writeback_rule(
    rule_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Get a single writeback rule by ID."""
    result = await db.execute(select(WritebackRule).where(WritebackRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="规则不存在",
        )
    return _writeback_rule_to_dict(rule)


@writeback_rules_router.put("/writeback-rules/{rule_id}")
async def update_writeback_rule(
    rule_id: str,
    body: WritebackRuleUpdate,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Update writeback rule fields. Only non-None fields are updated."""
    result = await db.execute(select(WritebackRule).where(WritebackRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="规则不存在",
        )

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(rule, field, value)
    rule.updated_at = datetime.now(timezone.utc)

    await db.flush()
    await db.refresh(rule)
    return _writeback_rule_to_dict(rule)


@writeback_rules_router.delete("/writeback-rules/{rule_id}")
async def delete_writeback_rule(
    rule_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Logical delete: set is_active=False (per D-08)."""
    result = await db.execute(select(WritebackRule).where(WritebackRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="规则不存在",
        )

    rule.is_active = False
    rule.updated_at = datetime.now(timezone.utc)
    await db.flush()
    return {"success": True}


@writeback_rules_router.get("/writeback-rules/{rule_id}/logs")
async def get_writeback_logs(
    rule_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Return WritebackLog entries for a rule ordered by triggered_at descending."""
    result = await db.execute(
        select(WritebackLog)
        .where(WritebackLog.rule_id == rule_id)
        .order_by(WritebackLog.triggered_at.desc())
    )
    logs = result.scalars().all()
    return [_writeback_log_to_dict(log) for log in logs]


@writeback_rules_router.post("/writeback-rules/{rule_id}/sync-components")
async def sync_writeback_components(
    rule_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Fetch YiDa form component definitions and cache in DB."""
    result = await db.execute(select(WritebackRule).where(WritebackRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="规则不存在",
        )

    try:
        components = await fetch_form_components(
            formUuid=rule.yida_form_uuid,
            appType=rule.yida_app_type,
            systemToken=rule.yida_system_token,
            userId=rule.yida_user_id,
        )
    except Exception as exc:
        logger.error("sync_writeback_components_failed", rule_id=rule_id, error=str(exc))
        raise HTTPException(status_code=500, detail="组件同步失败，请查看服务日志")

    if not components:
        raise HTTPException(status_code=500, detail="组件同步失败：未返回组件数据")

    # Normalize: parse label JSON i18n -> extract zh_CN plain text
    for comp in components:
        if not isinstance(comp, dict):
            continue
        raw_label = comp.get("label", "")
        if raw_label and raw_label.startswith("{"):
            try:
                label_obj = json.loads(raw_label)
                comp["label"] = label_obj.get("zh_CN") or label_obj.get("pureEn_US") or raw_label
            except (json.JSONDecodeError, AttributeError):
                pass

    rule.component_cache_json = {
        "components": components,
        "synced_at": datetime.now(timezone.utc).isoformat(),
    }
    rule.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(rule)

    return {
        "success": True,
        "component_count": len(components),
        "component_cache_json": rule.component_cache_json,
    }


@writeback_rules_router.get("/writeback-rules/{rule_id}/components")
async def get_writeback_components(
    rule_id: str,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Return cached component definitions for a writeback rule."""
    result = await db.execute(select(WritebackRule).where(WritebackRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="规则不存在",
        )
    return rule.component_cache_json or {}