---
phase: 05-demo
plan: 03
subsystem: services
tags: [dingtalk, webhook, hmac, sha256, idempotency, alert, aggregation, httpx, structlog]

# Dependency graph
requires:
  - phase: 05-01
    provides: "SQLAlchemy async engine, ORM models (SyncLog, AlertConfig, IdempotencyRecord), AsyncSessionLocal"
provides:
  - "DingTalk webhook alert service with HMAC-SHA256 signing and failure aggregation"
  - "Idempotency service with SHA256 key generation, 24h TTL duplicate detection, response storage, and cleanup"
  - "Service layer exports via app/services/__init__.py"
affects: [05-04, 05-05, 05-06]

# Tech tracking
tech-stack:
  added: []
  patterns: [fire-and-forget-alert, independent-async-session, sha256-idempotency-key, aggregation-window]

key-files:
  created:
    - app/services/alert_service.py
    - app/services/idempotency.py
  modified:
    - app/services/__init__.py

key-decisions:
  - "Alert service creates its own AsyncSession (fire-and-forget runs outside request lifecycle)"
  - "Idempotency key uses sorted form_instance_ids for ordering independence"
  - "session.merge (upsert) used for idempotency storage to handle edge cases"
  - "Alert sends count of recent failures, not individual failure details (aggregation window pattern)"

patterns-established:
  - "Independent session pattern: services create own AsyncSessionLocal() for use outside request lifecycle"
  - "Fire-and-forget pattern: all exceptions caught and logged, never propagate to caller"
  - "Aggregation window: queries SyncLog failures within configurable time range before sending alert"

requirements-completed: [WEB-04, ADV-04]

# Metrics
duration: 3min
completed: 2026-04-24
---

# Phase 05 Plan 03: Alert and Idempotency Services Summary

DingTalk webhook alert service with HMAC-SHA256 signing and failure aggregation window, plus idempotency service with SHA256 key generation and 24h TTL duplicate detection

## Performance

- **Duration:** 3 min
- **Started:** 2026-04-24T03:37:26Z
- **Completed:** 2026-04-24T03:40:17Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- DingTalk webhook alert service with HMAC signing, Markdown message formatting, and configurable aggregation window
- Idempotency service with deterministic SHA256 keys, 24h TTL, response storage via upsert, and expired record cleanup
- Both services self-contained with independent AsyncSession, safe for background task use
- Service layer __init__.py updated with new exports

## Task Commits

Each task was committed atomically:

1. **Task 1: DingTalk webhook alert service with aggregation** - `c701e49` (feat)
2. **Task 2: Idempotency service for duplicate request prevention** - `af88269` (feat)
3. **Export alert and idempotency services from __init__.py** - `7f057e1` (chore)

## Files Created/Modified
- `app/services/alert_service.py` - DingTalk webhook alert with HMAC-SHA256 signing, Markdown messages, failure aggregation within configurable window, fire-and-forget pattern
- `app/services/idempotency.py` - SHA256 key generation, check/store/cleanup functions with 24h TTL, independent sessions
- `app/services/__init__.py` - Added exports for send_sync_failure_alert, check_idempotency, store_idempotency_response, cleanup_expired_records

## Decisions Made
- Alert service creates its own AsyncSession because it runs in fire-and-forget tasks outside the FastAPI request lifecycle
- Idempotency key uses sorted form_instance_ids so request order does not affect the hash
- session.merge (upsert) used for idempotency storage to handle edge cases where a record already exists
- Alert message includes count of recent failures within the window rather than individual failure details, keeping messages concise

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- No .env file in worktree environment caused Settings() to fail during verification -- resolved by creating temporary .env with test values for verification only (not committed)

## User Setup Required
None - no external service configuration required. Alert webhook URL is configured via admin UI in a later plan.

## Next Phase Readiness
- Alert service ready to be wired into sync pipeline (Plan 05-04) via `asyncio.create_task(send_sync_failure_alert(...))`
- Idempotency service ready to be called at start of sync endpoint to detect duplicate requests
- Both services follow independent session pattern, no session-sharing issues with sync pipeline
- AlertConfig model already seeded in database with enabled=False, will be configurable via admin API

---
*Phase: 05-demo*
*Completed: 2026-04-24*

## Self-Check: PASSED

- All 3 files verified present on disk (alert_service.py, idempotency.py, __init__.py)
- All 3 commits (c701e49, af88269, 7f057e1) verified in git log
