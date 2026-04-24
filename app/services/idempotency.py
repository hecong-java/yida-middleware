"""Idempotency service for duplicate request prevention.

Implements ADV-04: detects duplicate requests within a 24-hour window
by hashing ``scheme_id`` + sorted ``form_instance_ids`` into a SHA256
key.  Stored responses allow the sync pipeline to return a cached
result instead of re-processing.

All functions create their own ``AsyncSession`` because they may be
called from background tasks or from the sync pipeline's own session
context.  This avoids session-sharing issues.
"""

import hashlib
from datetime import datetime, timedelta, timezone

import structlog
from sqlalchemy import select, delete

from app.db.engine import AsyncSessionLocal
from app.db.models import IdempotencyRecord

logger = structlog.get_logger("app.services.idempotency")

# Records expire after this many hours.
IDEMPOTENCY_TTL_HOURS = 24


# ---------------------------------------------------------------------------
# Key generation
# ---------------------------------------------------------------------------

def generate_idempotency_key(scheme_id: str, form_instance_ids: list[str]) -> str:
    """Generate a deterministic SHA256 key from scheme + instance IDs.

    Instance IDs are sorted so that the order does not affect the hash.
    """
    payload = f"{scheme_id}:{','.join(sorted(form_instance_ids))}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def check_idempotency(
    scheme_id: str,
    form_instance_ids: list[str],
) -> dict | None:
    """Check whether this request has been processed before.

    Returns the stored ``response_data`` dict if a valid (non-expired)
    record exists, or ``None`` for first-time requests.
    """
    key = generate_idempotency_key(scheme_id, form_instance_ids)
    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(IdempotencyRecord).where(IdempotencyRecord.id == key)
        )
        record = result.scalar_one_or_none()

        if record is None:
            logger.info("idempotency_new_request", key=key[:16])
            return None

        if record.expires_at > now:
            logger.info(
                "idempotency_replay_detected",
                key=key[:16],
                age_seconds=int((now - record.created_at).total_seconds()),
            )
            return record.response_data

        # Expired -- remove stale record
        logger.info("idempotency_record_expired", key=key[:16])
        await session.delete(record)
        await session.commit()
        return None


async def store_idempotency_response(
    scheme_id: str,
    form_instance_ids: list[str],
    response_data: dict,
) -> None:
    """Persist the response for a completed request.

    Uses ``session.merge`` (upsert) to handle edge cases where a
    record already exists from a previous attempt.
    """
    key = generate_idempotency_key(scheme_id, form_instance_ids)
    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as session:
        record = IdempotencyRecord(
            id=key,
            scheme_id=scheme_id,
            response_data=response_data,
            created_at=now,
            expires_at=now + timedelta(hours=IDEMPOTENCY_TTL_HOURS),
        )
        await session.merge(record)
        await session.commit()
        logger.info(
            "idempotency_response_stored",
            key=key[:16],
            ttl_hours=IDEMPOTENCY_TTL_HOURS,
        )


async def cleanup_expired_records() -> int:
    """Delete all expired idempotency records from the database.

    Returns the number of records deleted.
    """
    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as session:
        # Count first for logging
        count_result = await session.execute(
            select(IdempotencyRecord).where(IdempotencyRecord.expires_at < now)
        )
        expired = count_result.scalars().all()
        count = len(expired)

        if count > 0:
            await session.execute(
                delete(IdempotencyRecord).where(
                    IdempotencyRecord.expires_at < now
                )
            )
            await session.commit()

        logger.info("idempotency_cleanup", deleted_count=count)
        return count
