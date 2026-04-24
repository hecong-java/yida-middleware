---
phase: 05-demo
plan: 04
subsystem: sync-pipeline
tags: [database-driven, dynamic-mapping, idempotency, sync-logging, alerting, backward-compat, sqlalchemy, fastapi]

# Dependency graph
requires:
  - phase: 05-01
    provides: "SQLAlchemy async engine, ORM models (Scheme, SyncLog), get_db dependency"
  - phase: 05-03
    provides: "Idempotency service (check/store), alert service (fire-and-forget)"
provides:
  - "build_kingdee_payload with 8 optional dynamic mapping parameters and backward-compatible defaults"
  - "Sync endpoint with DB-driven scheme loading, idempotency, logging, and alerting"
  - "SyncPurchaseOrderRequest with optional schemeId field"
affects: [05-05, 05-06, 05-07]

# Tech tracking
tech-stack:
  added: []
  patterns: [dynamic-mapping-params, scheme-driven-sync, idempotency-replay-header, sync-log-audit-trail, fire-and-forget-alert]

key-files:
  created: []
  modified:
    - app/services/transform.py
    - app/routers/api.py
    - app/models/schemas.py

key-decisions:
  - "build_kingdee_payload keeps module-level constants as defaults for backward compatibility"
  - "SyncPurchaseOrderRequest.formInstanceIdList changed from list[str] to comma-separated str for YiDa connector compatibility"
  - "Idempotency replay returns Response with custom header instead of SyncPurchaseOrderResponse for header control"
  - "Sync logs use db.flush() for idempotent replay to avoid double-commit in get_db dependency"
  - "Failed syncs and errors both trigger fire-and-forget alerts via asyncio.create_task"

patterns-established:
  - "Parameter-with-default pattern: function accepts optional params falling back to module constants"
  - "Scheme-driven sync: load config from DB, pass to transform, override all hardcoded values"
  - "Idempotency gate: check before processing, store after, replay with X-Idempotent-Replay header"
  - "Audit trail: every sync outcome (success/failed/error) logged to SyncLog table"

requirements-completed: [WEB-01, WEB-02, ADV-04]

# Metrics
duration: 5min
completed: 2026-04-24
---

# Phase 05 Plan 04: Database-Driven Sync Pipeline Summary

Refactored sync pipeline to load field mappings from database schemes instead of hardcoded constants, with idempotency protection, database audit logging, and fire-and-forget failure alerting.

## Performance

- **Duration:** 5 min
- **Started:** 2026-04-24T03:45:01Z
- **Completed:** 2026-04-24T03:50:30Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- transform.py build_kingdee_payload accepts 8 optional mapping parameters with module-level constant defaults
- Sync endpoint loads Scheme config from DB when schemeId is provided, falls back to request body params otherwise
- Idempotency check before processing prevents duplicate sync within 24h window, returns cached response with X-Idempotent-Replay header
- Every sync outcome (success/failed/error) logged to SyncLog table with duration, status, and error details
- Failed syncs trigger DingTalk webhook alert via fire-and-forget asyncio.create_task
- Full backward compatibility: requests without schemeId work exactly as before

## Task Commits

Each task was committed atomically:

1. **Task 1: Refactor transform.py to accept dynamic mapping parameters** - `b7a48e1` (feat)
2. **Task 2: Integrate DB schemes, idempotency, logging, and alerts into sync endpoint** - `ef49a41` (feat)

## Files Created/Modified
- `app/services/transform.py` - build_kingdee_payload signature expanded with 8 optional params (header_mapping, entry_mapping, constant_fields, entry_constant_fields, entry_org_fields, subform_component_id, entry_id_yida_field, org_number); _validate_required_fields updated for dynamic mappings; SUBFORM_COMPONENT_ID and ENTRY_ID_YIDA_FIELD module constants added
- `app/routers/api.py` - Sync endpoint rewritten with DB scheme loading, idempotency gate, SyncLog audit, and alert firing; imports added for sqlalchemy, db models, idempotency, alert services
- `app/models/schemas.py` - SyncPurchaseOrderRequest updated with optional schemeId field; formInstanceIdList changed to comma-separated str; all YiDa params made optional

## Decisions Made
- Module-level constants (YIDA_TO_KINGDEE_HEADER_MAP, etc.) kept as default fallback values ensuring backward compatibility
- formInstanceIdList changed from list[str] to comma-separated str because YiDa connector sends comma-separated IDs
- Idempotency replay uses FastAPI Response directly to set X-Idempotent-Replay header (Pydantic response_model cannot set custom headers)
- SyncLog for replay uses db.flush() instead of db.commit() to work within get_db dependency's commit/rollback lifecycle

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- No .env file in worktree environment caused Settings() to fail during verification -- resolved by creating temporary .env with test values for verification only (not committed)

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Sync pipeline fully integrated with database layer
- Frontend (Plan 05-05) can create schemes via admin API and they will be immediately usable by the sync endpoint
- Idempotency prevents duplicate processing from YiDa connector retries
- Alert service fires on failures when alert config is enabled via admin UI
- Backward compatibility ensures existing YiDa connectors continue working without schemeId

---
*Phase: 05-demo*
*Completed: 2026-04-24*

## Self-Check: PASSED

- All 3 files verified present on disk
- All 2 commits (b7a48e1, ef49a41) verified in git log
