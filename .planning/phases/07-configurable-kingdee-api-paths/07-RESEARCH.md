# Phase 7: Configurable Kingdee API Paths - Research

**Researched:** 2026-04-28
**Domain:** Backend service refactoring, SQLAlchemy model changes, Alembic migration, React frontend updates
**Confidence:** HIGH

## Summary

This phase refactors the hardcoded Kingdee API integration into a configurable, step-level architecture. The current codebase has two parallel paths: a legacy single-step path in `api.py` that reads Kingdee config from the `Scheme` model, and a multi-step chain path via `step_executor.py` that already uses `SchemeStep` but ignores `target_api_path`. The refactoring consolidates these into a single execution path where every Kingdee call flows through a new `call_kingdee_api()` generic function, all Kingdee-related config moves from `Scheme` to `SchemeStep`, and the auto-writeback logic in `api.py` is removed entirely.

The key complexity is in the migration: `Scheme` loses 7 columns (`kingdee_api_path`, `org_number`, `header_mapping`, `entry_mapping`, `constant_fields`, `entry_constant_fields`, `entry_org_fields`) and `SchemeStep` gains 4 new columns (`entry_constant_fields`, `entry_org_fields`, `extra_headers`, `http_method`). The Phase 6 auto-migration created empty step rows that can be safely deleted. No data backfill is required per user decision D-40.

**Primary recommendation:** Execute changes in strict dependency order: (1) `config.py` + `kingdee_service.py` refactoring, (2) `models.py` + Alembic migration, (3) `admin/schemes.py` + `transform.py` API layer, (4) `step_executor.py` + `api.py` + `webhook_service.py` execution pipeline, (5) frontend. The migration must run before backend changes that reference new columns.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Complete path storage -- `target_api_path` stores full relative path including operation suffix (e.g., `pm/pm_purorderbill/add-YIDA`). No suffix concatenation by code.
- **D-02:** Empty `target_api_path` on step raises error with step name and config guidance. No fallback to scheme level.
- **D-03:** Query operations also use `target_api_path`. All Kingdee API calls use configured paths. No hardcoding.
- **D-04:** Webhook callback Kingdee queries also use step-configured paths.
- **D-05:** Post-sync writeback queries also use configured paths (as chained steps).
- **D-06:** New steps default `target_api_path` to empty string. No scheme-level path inheritance.
- **D-07:** Frontend marks `target_api_path` as required when `target_type` involves Kingdee API calls. Validates non-empty.
- **D-08:** Remove `scheme.kingdee_api_path` -- DB column + frontend display/edit + API endpoint all removed.
- **D-09:** Remove `scheme.header_mapping`, `scheme.entry_mapping` -- unified use of `step.field_mapping`.
- **D-10:** Remove `scheme.constant_fields`, `scheme.entry_constant_fields` -- moved to step level.
- **D-11:** Remove `scheme.entry_org_fields`, `scheme.org_number` -- moved to step level.
- **D-12:** Keep `scheme.subform_component_id` and `scheme.entry_id_yida_field` (YiDa-side config).
- **D-13:** Scheme model final: name, description, is_active, yida_app_type, yida_form_uuid, yida_system_token, yida_user_id, form_components, subform_component_id, entry_id_yida_field.
- **D-14:** Scheme list page simplified -- remove API path column, can show step count.
- **D-15:** Scheme API manages YiDa config only; step API manages Kingdee config.
- **D-16:** No auto-creation of empty step after scheme creation. User adds steps manually.
- **D-17:** `step.field_mapping` stores all mappings (header + entry), distinguished by `subform_component_id`.
- **D-18:** `step.constant_fields` includes org_number and all constants. org_number not a separate column.
- **D-19:** New `step.entry_constant_fields` JSON column -- constants injected into each billentry row.
- **D-20:** New `step.entry_org_fields` JSON column -- specifies which entry fields copy org_number from constant_fields.
- **D-21:** New `step.extra_headers` JSON column -- step-level headers supplementing/overriding common headers.
- **D-22:** New `step.http_method` column (default POST) -- configurable HTTP method per step.
- **D-23:** `subform_component_id` and `entry_id_yida_field` kept on both scheme and step.
- **D-24:** New `call_kingdee_api(api_path, payload, method="POST", extra_headers=None, timeout=30)` with built-in 401/token-expired retry.
- **D-25:** Delete `create_purchase_order`, `query_purchase_order`, `query_purchase_order_by_id`. All callers use `call_kingdee_api`.
- **D-26:** Delete `KINGDEE_PURCHASE_ORDER_URL` and `KINGDEE_QUERY_URL` constants. Keep path strings as comments/doc reference only.
- **D-27:** `call_kingdee_api` accepts relative path, internally concatenates `{KINGDEE_HOST}{KINGDEE_API_PREFIX}{target_api_path}` (auto-strips leading `/`).
- **D-28:** `call_kingdee_api` returns unified `{success, data, error, status_code}`.
- **D-29:** All imports updated in one pass (step_executor.py, api.py, webhook_service.py, etc.).
- **D-30:** URL prefix via env var `KINGDEE_API_PREFIX` with default `/kapi/v2/lyw8/`.
- **D-31:** All Kingdee API calls use `{KINGDEE_HOST}{KINGDEE_API_PREFIX}{target_api_path}` pattern.
- **D-32:** Backend validates `target_api_path` non-empty only.
- **D-33:** Logs record full URL (with prefix concatenation result).
- **D-34:** Frontend `target_api_path` is pure manual input. No preset directory, no placeholder examples.
- **D-35:** Completely remove auto-writeback logic in api.py (the entire try/except block after successful sync).
- **D-36:** Writeback as chained step configured by user explicitly.
- **D-37:** Remove legacy single-step path (schemes without steps raise error directly).
- **D-38:** Timeout remains step-level config (`timeout_seconds`), passed to `call_kingdee_api`.
- **D-39:** Single Alembic migration: (1) delete auto-migrated empty steps, (2) drop 7 scheme columns, (3) add 4 step columns.
- **D-40:** No data backfill. Existing schemes need manual step reconfiguration post-migration.
- **D-41:** SyncLog table unchanged.
- **D-42:** New env var `KINGDEE_API_PREFIX` (default `/kapi/v2/lyw8/`), update `.env.example` and `deploy/` config.
- **D-43:** No new Python dependencies.
- **D-44:** Phase 6 test endpoints (preview-mapping, test-flow) also updated to use `call_kingdee_api` + `step.target_api_path`.

### Claude's Discretion
- Frontend step editor layout for new fields
- `call_kingdee_api` detailed parameter design and error handling
- `build_kingdee_payload()` parameter signature refactoring
- Migration script specific implementation
- extra_headers Key-Value editor component selection
- Frontend step editor new field display timing (when to show/hide)

### Deferred Ideas (OUT OF SCOPE)
- Kingdee API path preset directory -- frontend UX optimization
- Data auto-backfill -- migration-time step population from scheme config
- Conditional branching flow -- multi-step chain conditional routing
- Multi-ERP system adaptation -- extensible to other systems
- Step parallel execution -- currently sequential only
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| REQ-7.1 | Make `target_api_path` in SchemeStep actually used by the execution pipeline. Replace hardcoded Kingdee API URLs with configurable paths read from step configuration. | `call_kingdee_api()` (D-24) replaces `create_purchase_order`/`query_purchase_order`. `step_executor.py` reads `step.target_api_path` and passes to `call_kingdee_api`. URL pattern: `{KINGDEE_HOST}{KINGDEE_API_PREFIX}{target_api_path}` (D-27, D-31). |
| REQ-7.2 | Move all Kingdee-related fields from Scheme to SchemeStep level. Remove auto-writeback logic. | 7 columns removed from Scheme (D-08 to D-11), 4 new columns added to SchemeStep (D-19 to D-22). Auto-writeback removed from api.py (D-35). Migration drops scheme columns and adds step columns (D-39). |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Kingdee API path configuration | API / Backend | -- | Step-level DB storage, read by execution pipeline |
| URL construction (prefix + path) | API / Backend | -- | `call_kingdee_api` concatenates `KINGDEE_HOST + KINGDEE_API_PREFIX + target_api_path` |
| Token lifecycle management | API / Backend | -- | Existing `KingdeeTokenManager` reused, no changes needed |
| Scheme CRUD (YiDa config only) | API / Backend | Browser / Client | Backend API simplified, frontend form simplified |
| Step CRUD (Kingdee config) | API / Backend | Browser / Client | Backend API extended with new fields, frontend editor expanded |
| Field mapping & payload building | API / Backend | -- | `transform.py` refactored to accept step-level params |
| Step execution orchestration | API / Backend | -- | `step_executor.py` updated to pass `target_api_path` |
| Frontend step editor | Browser / Client | -- | New fields: entry_constant_fields, entry_org_fields, extra_headers, http_method |
| Database schema evolution | Database / Storage | -- | Single Alembic migration, SQLite-specific considerations |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.115+ | Web framework | Project already uses it [VERIFIED: codebase] |
| SQLAlchemy 2.0 | -- | Async ORM | Project already uses it with Alembic [VERIFIED: models.py] |
| Pydantic v2 | 2.10+ | Data validation | FastAPI built-in [VERIFIED: models/schemas.py] |
| httpx | 0.28+ | Async HTTP client | Used in kingdee_service.py [VERIFIED: codebase] |
| structlog | 24.0+ | Structured logging | Project standard [VERIFIED: codebase] |
| Alembic | -- | DB migrations | Already configured [VERIFIED: alembic/ directory] |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| React + Ant Design | -- | Frontend UI | Step editor, scheme forms [VERIFIED: frontend code] |
| @dnd-kit/core | -- | Drag-and-drop step ordering | Already used in Steps.tsx [VERIFIED: codebase] |
| pydantic-settings | -- | Env configuration | `config.py` BaseSettings [VERIFIED: codebase] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| SQLite batch_alter_table | Raw ALTER TABLE | SQLite has limited ALTER TABLE support; batch_alter_table is required for constraint changes [VERIFIED: existing migrations use batch_alter_table] |

**Installation:**
No new dependencies needed (D-43).

## Architecture Patterns

### System Architecture Diagram

```
[YiDa HTTP Connector]
       |
       v
[api.py /sync endpoint]
       |
       +-- Load Scheme (YiDa config) + Steps (Kingdee config)
       |       |
       |       v
       |   [step_executor.py] -- reads step.target_api_path
       |       |
       |       v
       |   [transform.py] -- build payload from step.field_mapping,
       |                       step.constant_fields, step.entry_constant_fields,
       |                       step.entry_org_fields
       |       |
       |       v
       |   [kingdee_service.py] -- call_kingdee_api(target_api_path, payload)
       |       |
       |       +-- URL = KINGDEE_HOST + KINGDEE_API_PREFIX + target_api_path
       |       +-- Headers = _build_headers(token) + step.extra_headers
       |       +-- Retry on 401/token-expired
       |       |
       |       v
       |   [Kingdee K3 Cloud API]
       |       |
       |       v (response)
       |   Return {success, data, error, status_code}
       |
       +-- Return result to YiDa (no auto-writeback)

[Kingdee BOS Webhook]
       |
       v
[webhook.py] -- verify signature
       |
       v
[webhook_service.py] -- uses call_kingdee_api with step.target_api_path
       |
       v
[yida_service.py] -- writeback to YiDa
```

### Recommended Project Structure
```
app/
├── core/config.py          # Add KINGDEE_API_PREFIX
├── services/
│   ├── kingdee_service.py  # Refactor: call_kingdee_api(), delete old functions
│   ├── step_executor.py    # Update: use target_api_path + call_kingdee_api
│   ├── transform.py        # Refactor: simplify build_kingdee_payload signature
│   └── webhook_service.py  # Update: use call_kingdee_api
├── routers/
│   ├── api.py              # Simplify: remove legacy path + auto-writeback
│   └── webhook.py          # No changes (delegates to webhook_service)
├── admin/
│   └── schemes.py          # Update: remove Kingdee fields from scheme API, add step fields
├── db/
│   └── models.py           # Update: Scheme loses columns, SchemeStep gains columns
├── models/
│   └── schemas.py          # No changes (Pydantic request/response)
└── frontend/src/pages/
    └── Schemes/
        ├── Create.tsx      # Simplify: remove Kingdee config sections
        ├── Steps.tsx       # Expand: add new step fields
        ├── List.tsx        # Simplify: remove Kingdee API path column
        └── Mappings.tsx    # May need updates if scheme-level mappings removed
```

### Pattern 1: Generic API Caller with Retry
**What:** Single function `call_kingdee_api()` replaces all specific Kingdee functions
**When to use:** Every Kingdee API call in the system
**Example:**
```python
async def call_kingdee_api(
    api_path: str,
    payload: dict,
    method: str = "POST",
    extra_headers: dict | None = None,
    timeout: int = 30,
) -> dict:
    """Generic Kingdee API caller with token retry."""
    token = await kingdee_token_manager.get_token()
    headers = _build_headers(token)
    if extra_headers:
        headers.update(extra_headers)

    # Strip leading slash from path
    clean_path = api_path.lstrip("/")
    url = f"{settings.KINGDEE_HOST}{settings.KINGDEE_API_PREFIX}{clean_path}"

    async with httpx.AsyncClient(timeout=float(timeout)) as client:
        response = await client.request(method, url, headers=headers, json=payload)

        # Token retry logic
        need_retry = response.status_code == 401
        if not need_retry and response.status_code == 200:
            data = response.json()
            if _is_token_expired_error(data):
                need_retry = True

        if need_retry:
            new_token = await kingdee_token_manager.force_refresh()
            headers["accesstoken"] = new_token
            response = await client.request(method, url, headers=headers, json=payload)

    if response.status_code != 200:
        return {"success": False, "error": f"HTTP {response.status_code}: {response.text}", "data": None, "status_code": response.status_code}

    data = response.json()
    if data.get("status") is True:
        return {"success": True, "data": data, "error": None, "status_code": 200}
    else:
        error_msg = data.get("message", data.get("msg", str(data)))
        return {"success": False, "error": str(error_msg), "data": data, "status_code": 200}
```

### Pattern 2: Step-Level Configuration Flow
**What:** Each step carries its own Kingdee config, no scheme-level fallback
**When to use:** When building payloads and calling APIs in the execution pipeline
**Example:**
```python
# In execute_single_step:
if not step.target_api_path:
    return {
        "success": False,
        "error": f"步骤 '{step.name}' 缺少 target_api_path 配置，请在方案管理中设置"
    }
result = await call_kingdee_api(
    api_path=step.target_api_path,
    payload=payload,
    method=step.http_method or "POST",
    extra_headers=step.extra_headers,
    timeout=step.timeout_seconds or 30,
)
```

### Anti-Patterns to Avoid
- **Fallback to scheme-level config:** D-02 explicitly forbids this. Empty `target_api_path` is an error, not a case for reading `scheme.kingdee_api_path`.
- **URL concatenation without stripping:** `target_api_path` might start with `/`. Must `lstrip("/")` before concatenation (D-27).
- **Partial import updates:** D-29 requires all imports updated in one pass. Leaving stale imports to `create_purchase_order` will cause runtime errors.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Token retry on 401 | Custom retry per caller | `_build_headers()` + `call_kingdee_api()` built-in retry | DRY, consistent across all Kingdee calls |
| URL prefix configuration | Hardcoded `/kapi/v2/lyw8/` | `settings.KINGDEE_API_PREFIX` env var | D-30: configurable per deployment |
| SQLite column drops | `ALTER TABLE DROP COLUMN` directly | `batch_alter_table` in Alembic | SQLite has limited ALTER support; batch mode handles it correctly |
| Key-Value pair editing UI | Custom component from scratch | Reuse existing `FieldMappingList` pattern in Steps.tsx | Already proven pattern for key-value editing |

**Key insight:** The existing `FieldMappingList` component in Steps.tsx is already a reusable key-value pair editor. The `extra_headers`, `entry_constant_fields`, and `entry_org_fields` editors can reuse this pattern or slight variations of it.

## Common Pitfalls

### Pitfall 1: SQLite Column Drop Limitations
**What goes wrong:** SQLite does not support `DROP COLUMN` before version 3.35.0 (2021-03-12). The project uses SQLite as the database (verified from `DATABASE_URL` default in config.py).
**Why it happens:** Standard Alembic `op.drop_column()` may fail on older SQLite.
**How to avoid:** Use `batch_alter_table` context manager for all column operations on SQLite. The existing migration `f9a12b34c567` already uses this pattern. [VERIFIED: codebase uses `batch_alter_table`]
**Warning signs:** `sqlite3.OperationalError: near "DROP": syntax error`

### Pitfall 2: Stale Import References
**What goes wrong:** After deleting `create_purchase_order` from `kingdee_service.py`, any file still importing it will crash at import time.
**Why it happens:** Multiple files import from kingdee_service: `api.py` (line 16), `step_executor.py` (line 166), `webhook_service.py` (line 14).
**How to avoid:** D-29: Update ALL imports in a single coordinated pass. Verify with grep before marking complete.
**Warning signs:** `ImportError: cannot import name 'create_purchase_order' from 'app.services.kingdee_service'`

### Pitfall 3: Breaking the Unique Constraint During Migration
**What goes wrong:** Deleting empty auto-migrated steps and then creating new steps might violate the `uq_scheme_steps_scheme_order` unique constraint if the deletion is not committed before new inserts.
**Why it happens:** The Phase 6 migration (f9a12b34c567) added `UNIQUE(scheme_id, step_order)`.
**How to avoid:** Ensure deletion of empty steps happens and is flushed before any other step operations. Or delete all existing empty steps first (D-39 step 1), then make column changes.
**Warning signs:** `IntegrityError: UNIQUE constraint failed: scheme_steps.scheme_id, scheme_steps.step_order`

### Pitfall 4: Frontend-Backend Contract Mismatch
**What goes wrong:** Frontend sends fields that no longer exist on the backend (e.g., `kingdee_api_path`, `org_number` in scheme create/update requests), or backend returns fields the frontend expects but no longer exists.
**Why it happens:** `SchemeCreate` and `SchemeUpdate` Pydantic models in `admin/schemes.py` still include removed fields.
**How to avoid:** Update Pydantic models AND frontend in sync. Remove fields from `SchemeCreate`, `SchemeUpdate`, `_scheme_to_dict`, and frontend forms simultaneously.
**Warning signs:** HTTP 422 validation errors, or silent data loss when extra fields are ignored.

### Pitfall 5: Auto-Writeback Removal Leaves Dead Code
**What goes wrong:** The auto-writeback block in `api.py` (lines 171-221) imports `query_purchase_order_by_id`, `reverse_transform_to_yida`, and `writeback_kingdee_changes`. Removing this block should also clean up these imports.
**Why it happens:** The imports are inside the try block (lazy imports), but `reverse_transform_to_yida` is also imported at the top of `step_executor.py`.
**How to avoid:** After removing the auto-writeback block, grep for all remaining references to these functions to confirm they are still needed elsewhere.
**Warning signs:** `flake8` or linter warnings about unused imports.

### Pitfall 6: Mappings.tsx Breaks When Scheme-Level Mappings Removed
**What goes wrong:** The Mappings page (`Mappings.tsx`) reads and writes `scheme.header_mapping` and `scheme.entry_mapping` directly. When these columns are removed from the Scheme model, the mapping CRUD endpoints (`GET/PUT /schemes/{id}/mappings`) will fail.
**Why it happens:** D-09 says remove `scheme.header_mapping` and `scheme.entry_mapping`, but the Mappings page still operates at scheme level.
**How to avoid:** The Mappings page needs to either be removed, redirected to step-level mapping, or adapted. Since D-17 says `step.field_mapping` stores all mappings, the Mappings UI concept may need to move to the step editor. This is a significant frontend change.
**Warning signs:** 500 errors on `GET /admin/api/schemes/{id}/mappings` after migration.

## Code Examples

### Current State: kingdee_service.py (to be replaced)

The current file has 3 public functions and 2 hardcoded URL constants:

```python
# Current: Line 26-30 -- hardcoded URLs
KINGDEE_PURCHASE_ORDER_URL = (
    f"{settings.KINGDEE_HOST}/kapi/v2/lyw8/pm/pm_purorderbill/add-YIDA"
)
KINGDEE_QUERY_URL = f"{settings.KINGDEE_HOST}/kapi/v2/lyw8/pm/pm_purorderbill/YIDA_CGDD_CX"

# Current: Line 112-155 -- create_purchase_order (to be deleted)
async def create_purchase_order(payload: dict) -> dict: ...

# Current: Line 43-58 -- query_purchase_order (to be deleted)
async def query_purchase_order(billno: str) -> dict | None: ...

# Current: Line 61-76 -- query_purchase_order_by_id (to be deleted)
async def query_purchase_order_by_id(order_id: str) -> dict | None: ...
```

[VERIFIED: codebase lines 26-30, 43-76, 112-155]

### Current State: step_executor.py (to be updated)

Line 166: `from app.services.kingdee_service import create_purchase_order, query_purchase_order`
Line 226: `result = await create_purchase_order(payload)` -- does NOT use `step.target_api_path`
Line 237: `query_result = await query_purchase_order(billno)` -- hardcoded query
Line 260: `query_result = await query_purchase_order(billno)` -- another hardcoded query
Line 301-307: `build_kingdee_payload()` call passes `resolved_mapping` as `header_mapping` -- this needs reworking for unified field_mapping

[VERIFIED: codebase step_executor.py lines 166, 226, 237, 260, 301-307]

### Current State: api.py (to be simplified)

Lines 152-168: Legacy single-step path that reads scheme-level Kingdee fields
Lines 170-221: Auto-writeback logic that queries Kingdee and writes back to YiDa -- TO BE REMOVED (D-35)
Line 16: `from app.services.kingdee_service import create_purchase_order` -- stale import

[VERIFIED: codebase api.py lines 152-168, 170-221]

### Current State: models.py (to be modified)

Scheme model (lines 35-83): Contains 7 columns to remove:
- `kingdee_api_path` (line 56)
- `org_number` (line 57)
- `header_mapping` (line 60)
- `entry_mapping` (line 61)
- `constant_fields` (line 64)
- `entry_constant_fields` (line 65)
- `entry_org_fields` (line 68)

SchemeStep model (lines 149-180): Needs 4 new columns:
- `entry_constant_fields` (JSON)
- `entry_org_fields` (JSON)
- `extra_headers` (JSON)
- `http_method` (String, default="POST")

[VERIFIED: codebase models.py]

### config.py Addition

```python
# Add to Settings class (after KINGDEE_IDENTITY):
KINGDEE_API_PREFIX: str = "/kapi/v2/lyw8/"
```

[VERIFIED: config.py current structure supports this addition pattern]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hardcoded Kingdee URLs | Configurable per-step paths | This phase (7) | All Kingdee API calls become configurable without code changes |
| Scheme-level Kingdee config | Step-level Kingdee config | This phase (7) | Multi-step chains can target different Kingdee APIs |
| Auto-writeback in sync endpoint | Explicit chained steps | This phase (7) | Writeback becomes user-configurable, not automatic |
| `create_purchase_order` / `query_purchase_order` | `call_kingdee_api()` | This phase (7) | Single generic function for all Kingdee calls |

**Deprecated/outdated:**
- `KINGDEE_PURCHASE_ORDER_URL` constant: Replaced by `KINGDEE_API_PREFIX` + `step.target_api_path`
- `KINGDEE_QUERY_URL` constant: Same replacement
- Legacy single-step path in `api.py`: Removed entirely (D-37)

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | SQLite version supports `batch_alter_table` column drops correctly | Common Pitfalls | Migration fails; need to verify SQLite version or use recreate-table approach |
| A2 | The `Mappings.tsx` page should be removed or significantly refactored since `scheme.header_mapping` and `scheme.entry_mapping` are being removed | Common Pitfalls | If mapping functionality is still needed at scheme level, D-09 may need revisiting |
| A3 | The Phase 6 auto-migrated empty steps have `target_api_path = ""` and all mapping fields empty, so they can be safely deleted | Migration | If steps have user-configured data, deletion loses it |
| A4 | `build_kingdee_payload()` in `transform.py` is only called from `step_executor.py` (yida_query path, lines 301-307) and `api.py` (legacy path, lines 154-164). After removing legacy path, only `step_executor.py` calls it. | Architecture | If other callers exist, they need updating too |
| A5 | The `Mappings.tsx` endpoint `GET/PUT /schemes/{id}/mappings` operates on scheme-level mappings which are being removed. These endpoints may need to be removed or adapted. | Frontend | Broken endpoints after migration |

## Open Questions

1. **Mappings page fate**
   - What we know: D-09 removes `scheme.header_mapping` and `scheme.entry_mapping`. Mappings.tsx currently operates on these fields via the `/mappings` endpoints.
   - What's unclear: Should the Mappings page be (a) removed entirely, (b) redirect to step-level mapping in Steps.tsx, or (c) adapted to work with step-level field_mapping?
   - Recommendation: Since D-17 says `step.field_mapping` stores all mappings and the step editor already has field mapping UI, the Mappings page could be simplified or its functionality merged into Steps.tsx. The `/mappings` endpoints should be removed or deprecated.

2. **build_kingdee_payload() future role**
   - What we know: `build_kingdee_payload()` in `transform.py` has 10 parameters including `header_mapping`, `entry_mapping`, `constant_fields`, `entry_constant_fields`, `entry_org_fields`, `org_number`. Many of these are being moved to step-level.
   - What's unclear: Should `build_kingdee_payload()` be simplified to accept a `SchemeStep` object directly, or keep the explicit parameter interface?
   - Recommendation: Under Claude's discretion per D-context. Simplifying to accept step-level config directly would reduce parameter count.

3. **Webhook service step resolution**
   - What we know: `webhook_service.py` currently has no concept of steps. It uses hardcoded `query_purchase_order()` calls. D-04 says webhook queries should also use step-configured paths.
   - What's unclear: How does the webhook service know which step/step's `target_api_path` to use? The webhook endpoint receives raw event data from Kingdee, not a scheme/step reference.
   - Recommendation: The webhook may need to look up schemes that have `kingdee_webhook` trigger type steps, then use those steps' `target_api_path` for the query. This is a design decision that needs confirmation.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.10+ | Runtime | ✓ | -- | -- |
| SQLite | Database | ✓ | -- | -- |
| Node.js | Frontend build | ✓ | -- | -- |
| Alembic | Migrations | ✓ | -- | -- |

**Missing dependencies with no fallback:**
- None

**Missing dependencies with fallback:**
- None

## Validation Architecture

nyquist_validation is `false` in `.planning/config.json`. Skipping this section.

## Sources

### Primary (HIGH confidence)
- Full codebase audit of all 12 canonical reference files listed in CONTEXT.md
- `app/services/kingdee_service.py` -- all 156 lines analyzed
- `app/services/step_executor.py` -- all 445 lines analyzed
- `app/db/models.py` -- all 202 lines analyzed
- `app/routers/api.py` -- all 299 lines analyzed
- `app/admin/schemes.py` -- all 584 lines analyzed
- `app/services/transform.py` -- all 518 lines analyzed
- `app/services/webhook_service.py` -- all 212 lines analyzed
- `app/core/config.py` -- all 63 lines analyzed
- `alembic/versions/e77456976e26_add_phase6_tables.py` -- migration analyzed
- `alembic/versions/f9a12b34c567_add_unique_constraint_scheme_steps_order.py` -- migration analyzed
- Frontend: Create.tsx, Steps.tsx, List.tsx, Mappings.tsx -- all analyzed

### Secondary (MEDIUM confidence)
- CONTEXT.md decisions D-01 through D-44 -- locked by user

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all verified by direct codebase audit
- Architecture: HIGH - execution paths traced through code
- Pitfalls: HIGH - identified from code analysis and SQLite documentation
- Migration: MEDIUM - SQLite column drop behavior depends on version

**Research date:** 2026-04-28
**Valid until:** 2026-05-28 (stable codebase, no external dependencies changing)
