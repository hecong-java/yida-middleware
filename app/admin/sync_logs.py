"""Admin sync log query endpoints with pagination and filtering.

Provides paginated list with scheme/status/date filters,
plus single log detail view.
All endpoints require JWT authentication via verify_admin_token.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import verify_admin_token
from app.db.engine import get_db
from app.db.models import Scheme, SyncLog

logs_router = APIRouter()


def _log_to_dict(log: SyncLog, scheme_name: str | None = None) -> dict:
    """Serialize a SyncLog ORM object to a response dict."""
    result = {
        "id": log.id,
        "scheme_id": log.scheme_id,
        "status": log.status,
        "form_instance_ids": log.form_instance_ids,
        "error_message": log.error_message,
        "duration_ms": log.duration_ms,
        "idempotency_key": log.idempotency_key,
        "is_replay": log.is_replay,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }
    if scheme_name is not None:
        result["scheme_name"] = scheme_name
    return result


@logs_router.get("/logs")
async def list_sync_logs(
    scheme_id: str | None = Query(None, description="Filter by scheme ID"),
    status_filter: str | None = Query(None, alias="status", description="Filter by status"),
    date_from: str | None = Query(None, description="ISO date string, e.g. 2026-01-01"),
    date_to: str | None = Query(None, description="ISO date string, e.g. 2026-12-31"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """List sync logs with optional filtering and pagination.

    Supports filtering by scheme_id, status, and date range.
    Returns paginated results with scheme name via join.
    """
    # Base query with join to get scheme name
    query = select(SyncLog, Scheme.name.label("scheme_name")).outerjoin(
        Scheme, SyncLog.scheme_id == Scheme.id
    )

    # Apply filters
    if scheme_id is not None:
        query = query.where(SyncLog.scheme_id == scheme_id)
    if status_filter is not None:
        query = query.where(SyncLog.status == status_filter)
    if date_from is not None:
        from datetime import datetime
        try:
            dt_from = datetime.fromisoformat(date_from)
            query = query.where(SyncLog.created_at >= dt_from)
        except ValueError:
            pass
    if date_to is not None:
        from datetime import datetime
        try:
            dt_to = datetime.fromisoformat(date_to)
            query = query.where(SyncLog.created_at <= dt_to)
        except ValueError:
            pass

    # Count total
    count_query = select(func.count()).select_from(SyncLog)
    if scheme_id is not None:
        count_query = count_query.where(SyncLog.scheme_id == scheme_id)
    if status_filter is not None:
        count_query = count_query.where(SyncLog.status == status_filter)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Order by created_at desc and paginate
    query = query.order_by(SyncLog.created_at.desc())
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    rows = result.all()

    items = []
    for row in rows:
        log = row[0]
        scheme_name = row[1]
        items.append(_log_to_dict(log, scheme_name))

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@logs_router.get("/logs/{log_id}")
async def get_sync_log_detail(
    log_id: int,
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Get a single sync log detail by ID, including full JSON fields."""
    result = await db.execute(
        select(SyncLog, Scheme.name.label("scheme_name"))
        .outerjoin(Scheme, SyncLog.scheme_id == Scheme.id)
        .where(SyncLog.id == log_id)
    )
    row = result.first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="日志不存在",
        )

    log = row[0]
    scheme_name = row[1]
    return {
        "id": log.id,
        "scheme_id": log.scheme_id,
        "scheme_name": scheme_name,
        "status": log.status,
        "form_instance_ids": log.form_instance_ids,
        "request_params": log.request_params,
        "kingdee_response": log.kingdee_response,
        "error_message": log.error_message,
        "duration_ms": log.duration_ms,
        "idempotency_key": log.idempotency_key,
        "is_replay": log.is_replay,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }
