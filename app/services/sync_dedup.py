"""In-memory sync deduplication to prevent Yida writeback loops.

When the middleware writes back to Yida, Yida detects the form change
and fires another connection trigger, causing an infinite loop.

This module provides a short-window dedup check: if the same
(scheme_id, form_instance_ids) hits the sync endpoint within N seconds,
it is rejected as a duplicate.
"""

import time

import structlog

logger = structlog.get_logger("app.services.sync_dedup")

# In-memory dedup: key -> monotonic timestamp
_dedup_cache: dict[str, float] = {}


def _make_key(scheme_id: str, form_instance_ids: list[str]) -> str:
    """Create a dedup key from scheme_id + sorted instance IDs."""
    sorted_ids = ",".join(sorted(form_instance_ids))
    return f"{scheme_id}:{sorted_ids}"


def check_sync_dedup(
    scheme_id: str,
    form_instance_ids: list[str],
    window_seconds: int = 120,
) -> bool:
    """Check if this request is a duplicate within the dedup window.

    Returns True  if DUPLICATE (should be skipped).
    Returns False if this is a new request (should proceed).

    Side-effect: registers the current request timestamp.
    """
    key = _make_key(scheme_id, form_instance_ids)
    now = time.monotonic()

    # Lazy cleanup of expired entries
    expired = [k for k, ts in _dedup_cache.items() if now - ts > window_seconds]
    for k in expired:
        del _dedup_cache[k]

    if key in _dedup_cache:
        age = now - _dedup_cache[key]
        if age < window_seconds:
            logger.warning(
                "sync_dedup_duplicate_detected",
                key=key[:32],
                age_seconds=int(age),
                window_seconds=window_seconds,
            )
            return True

    _dedup_cache[key] = now
    return False
