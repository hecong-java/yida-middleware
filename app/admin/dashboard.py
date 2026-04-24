"""Admin dashboard statistics endpoint.

Returns aggregate stats: total active schemes, sync counts,
success rate, and recent failures.
All endpoints require JWT authentication via verify_admin_token.
"""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import verify_admin_token
from app.db.engine import get_db
from app.db.models import Scheme, SyncLog

dashboard_router = APIRouter()


@dashboard_router.get("/dashboard")
async def get_dashboard_stats(
    payload: dict = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
):
    """Return dashboard statistics.

    - total_schemes: count of active schemes
    - total_syncs_24h: total sync operations in last 24 hours
    - success_rate_24h: percentage of "success" status in last 24h
    - failed_syncs_24h: count of "failed" or "error" status in last 24h
    - recent_failures: last 10 failed/error SyncLog entries
    """
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=24)

    # Total active schemes
    schemes_result = await db.execute(
        select(func.count()).select_from(Scheme).where(Scheme.is_active == True)
    )
    total_schemes = schemes_result.scalar() or 0

    # Total syncs in last 24h
    total_syncs_result = await db.execute(
        select(func.count())
        .select_from(SyncLog)
        .where(SyncLog.created_at >= cutoff)
    )
    total_syncs_24h = total_syncs_result.scalar() or 0

    # Success count in last 24h
    success_result = await db.execute(
        select(func.count())
        .select_from(SyncLog)
        .where(SyncLog.created_at >= cutoff, SyncLog.status == "success")
    )
    success_count_24h = success_result.scalar() or 0

    # Failed count in last 24h
    failed_result = await db.execute(
        select(func.count())
        .select_from(SyncLog)
        .where(
            SyncLog.created_at >= cutoff,
            SyncLog.status.in_(["failed", "error"]),
        )
    )
    failed_syncs_24h = failed_result.scalar() or 0

    # Success rate
    success_rate_24h = round((success_count_24h / total_syncs_24h) * 100, 1) if total_syncs_24h > 0 else 0

    # Recent failures (last 10)
    recent_failures_result = await db.execute(
        select(SyncLog, Scheme.name.label("scheme_name"))
        .outerjoin(Scheme, SyncLog.scheme_id == Scheme.id)
        .where(SyncLog.status.in_(["failed", "error"]))
        .order_by(SyncLog.created_at.desc())
        .limit(10)
    )
    recent_failures = []
    for row in recent_failures_result.all():
        log = row[0]
        scheme_name = row[1]
        recent_failures.append({
            "id": log.id,
            "scheme_id": log.scheme_id,
            "scheme_name": scheme_name,
            "status": log.status,
            "error_message": log.error_message,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        })

    return {
        "total_schemes": total_schemes,
        "total_syncs_24h": total_syncs_24h,
        "success_rate_24h": success_rate_24h,
        "failed_syncs_24h": failed_syncs_24h,
        "recent_failures": recent_failures,
    }
