---
phase: 03-data-flow-engine
plan: 01
subsystem: api
tags: [fastapi, pydantic, httpx, yida, kingdee, data-pipeline, field-mapping]

# Dependency graph
requires:
  - phase: 02-authentication-layer
    provides: "DingTalk and Kingdee token managers with get_token/force_refresh, API Key auth dependency"
provides:
  - "POST /api/purchase-order/sync endpoint with full YiDa->Kingdee pipeline"
  - "Pydantic request/response schemas (SyncPurchaseOrderRequest, SyncPurchaseOrderResponse)"
  - "YiDa batchGet form data retrieval via DingTalk access_token"
  - "Field mapping dictionaries and Kingdee payload assembly with billentry array"
  - "Kingdee purchase order creation with 401 auto-retry"
  - "22 integration tests covering all 11 requirements (DATA-01 through API-03)"
affects: [04-deployment]

# Tech tracking
tech-stack:
  added: []
  patterns: ["per-call httpx.AsyncClient pattern", "service function mock strategy for TestClient tests"]

key-files:
  created:
    - app/models/schemas.py
    - app/services/yida_service.py
    - app/services/transform.py
    - app/services/kingdee_service.py
    - tests/test_data_flow.py
  modified:
    - app/models/__init__.py
    - app/services/__init__.py
    - app/routers/api.py
    - tests/test_auth_api_key.py

key-decisions:
  - "YiDa access_token passed as query param (not header) per DingTalk old-domain API convention"
  - "discounttype hardcoded as STRING 'NULL' not JSON null per Kingdee API requirement"
  - "Service-level mock strategy for TestClient tests to avoid httpx mock conflicts"
  - "All instances form single purchase order group (Demo simplification per D-03)"

patterns-established:
  - "Service modules in app/services/ with async functions and per-call httpx.AsyncClient"
  - "Token manager consumption via imported singleton from app.auth modules"
  - "Transform layer with mapping dicts and constant fields at module level"
  - "401 retry pattern: detect status_code, call force_refresh, retry once"

requirements-completed: [DATA-01, DATA-02, XFORM-01, XFORM-02, XFORM-03, KING-01, KING-02, KING-03, API-01, API-02, API-03]

# Metrics
duration: 15min
completed: 2026-04-21
---

# Phase 3 Plan 1: Data Flow Engine Summary

**End-to-end YiDa-to-Kingdee data pipeline with batchGet form retrieval, field mapping with billentry array assembly, Kingdee purchase order submission with 401 retry, and 22 passing tests**

## Performance

- **Duration:** 15 min
- **Started:** 2026-04-21T07:16:06Z
- **Completed:** 2026-04-21T07:31:53Z
- **Tasks:** 3
- **Files modified:** 8

## Accomplishments
- Complete data pipeline: POST /api/purchase-order/sync accepts YiDa trigger, queries form data, transforms to Kingdee payload with billentry array, submits purchase order
- Field mapping dictionaries (YIDA_TO_KINGDEE_HEADER_MAP, YIDA_TO_KINGDEE_ENTRY_MAP) with constant fields and validation
- 401 auto-retry pattern in Kingdee service using force_refresh with single retry
- 22 tests covering all 11 requirements (DATA-01 through API-03) plus updated existing auth tests

## Task Commits

Each task was committed atomically:

1. **Task 1: Create Pydantic schemas and service modules** - `4eb0cdc` (feat)
2. **Task 2: Wire up /purchase-order/sync endpoint** - `e71ed1f` (feat)
3. **Task 3: Write integration tests** - `2aea3ca` (test)

## Files Created/Modified
- `app/models/schemas.py` - SyncPurchaseOrderRequest (5 fields, formInstanceIdList bounded 1-100) and SyncPurchaseOrderResponse
- `app/models/__init__.py` - Exports both Pydantic models
- `app/services/yida_service.py` - fetch_form_instances via DingTalk batchGet with access_token as query param
- `app/services/transform.py` - build_kingdee_payload with mapping dicts, constant fields, required field validation
- `app/services/kingdee_service.py` - create_purchase_order with proper headers, 401 retry via force_refresh
- `app/services/__init__.py` - Exports all three service functions
- `app/routers/api.py` - POST /purchase-order/sync replacing /test placeholder
- `tests/test_data_flow.py` - 22 tests covering request validation, YiDa integration, transform, Kingdee integration, response format
- `tests/test_auth_api_key.py` - Updated to use /purchase-order/sync instead of /test

## Decisions Made
- YiDa access_token as query param per DingTalk old-domain API (oapi.dingtalk.com) convention -- this is a known pitfall from research
- discounttype as STRING "NULL" not JSON null per Kingdee API requirement
- Service-level mock strategy for TestClient integration tests: mock service functions in api router module to avoid httpx.AsyncClient mock conflicts with TestClient's internal httpx usage
- Single group processing: all instances form one purchase order (Demo simplification)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Updated test_auth_api_key.py to use new endpoint**
- **Found during:** Task 3 (integration tests)
- **Issue:** Existing tests referenced removed /test endpoint, causing 404 failures
- **Fix:** Updated test_auth_api_key.py to POST to /api/purchase-order/sync with valid body and mocked services
- **Files modified:** tests/test_auth_api_key.py
- **Verification:** All 47 tests pass (22 new + 25 existing)
- **Committed in:** 2aea3ca (Task 3 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Necessary to maintain test suite integrity after endpoint replacement. No scope creep.

## Issues Encountered

Initial TestClient tests failed because mocking httpx.AsyncClient at the service module level caused conflicts with TestClient's internal use of httpx. Resolved by using a two-tier mock strategy:
- Service-level tests (YiDa, Kingdee): mock httpx.AsyncClient directly in service modules with MagicMock + AsyncMock for __aenter__/__aexit__
- Endpoint-level tests (request validation, response format): mock service functions at the router module level (app.routers.api.fetch_form_instances, app.routers.api.create_purchase_order)

## User Setup Required

None - no external service configuration required beyond what Phase 2 established.

## Next Phase Readiness
- Full data pipeline operational and tested
- Ready for Phase 04 deployment (Systemd/Nginx/HTTPS configuration)
- Field mapping dictionaries use placeholder component IDs -- user needs to provide actual YiDa form field IDs at deployment

---
*Phase: 03-data-flow-engine*
*Completed: 2026-04-21*

## Self-Check: PASSED

- All 10 created/modified files verified present on disk
- All 3 task commits verified in git log: 4eb0cdc, e71ed1f, 2aea3ca
- All 47 tests pass (22 new + 25 existing, no regressions)
