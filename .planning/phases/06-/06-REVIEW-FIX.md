---
phase: 06-
fixed_at: 2026-04-27T12:45:00Z
review_path: .planning/phases/06-/06-REVIEW.md
iteration: 1
findings_in_scope: 9
fixed: 9
skipped: 0
status: all_fixed
---

# Phase 06: Code Review Fix Report

**Fixed at:** 2026-04-27T12:45:00Z
**Source review:** .planning/phases/06-/06-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 9
- Fixed: 9
- Skipped: 0

## Fixed Issues

### CR-01: NameError crash in multi-step sync path -- `payload` undefined

**Files modified:** `app/routers/api.py`
**Commit:** c049a4f
**Applied fix:** Changed the billno extraction at line 182 to check whether the multi-step path was taken. When `steps` exist (multi-step path), billno is extracted from `chain_result` instead of referencing the undefined `payload` variable. The legacy single-step paths continue to use `payload` as before.

### CR-02: Test/preview endpoints create real Kingdee orders -- documented as side-effect-free

**Files modified:** `app/services/step_executor.py`, `app/admin/schemes.py`
**Commit:** 6cc4409
**Applied fix:** Added `dry_run: bool = False` parameter to both `execute_single_step` and `execute_step_chain`. When `dry_run=True`, the `yida_trigger/kingdee_api` and `yida_query/kingdee_api` paths return the assembled payload without calling `create_purchase_order`. Both `preview-mapping` and `test-flow` endpoints now pass `dry_run=True`.

### WR-01: Duplicate function definition `_convert_timestamp_to_date` in transform.py

**Files modified:** `app/services/transform.py`
**Commit:** 1337a6f
**Applied fix:** Removed the first (dead code) definition at line 17-27. Fixed the second definition at line 103 to use `tz=timezone.utc` in `datetime.fromtimestamp()` and removed the redundant local `from datetime import datetime` import (module-level import already exists).

### WR-02: Pydantic model `StepConfig` uses mutable default values

**Files modified:** `app/admin/schemes.py`
**Commit:** ec349fe
**Applied fix:** Changed `field_mapping: dict = {}`, `response_mapping: dict = {}`, and `constant_fields: dict = {}` to use `Field(default_factory=dict)` consistently, matching the existing pattern in `SchemeCreate`.

### WR-03: Unvalidated `body: dict` in preview-mapping and test-flow endpoints

**Files modified:** `app/admin/schemes.py`
**Commit:** 96b8b13
**Applied fix:** Created `PreviewMappingRequest` (with `step_index: int = 0`, `form_instance_id: str = ""`) and `TestFlowRequest` (with `form_instance_id: str = ""`) Pydantic models. Updated both endpoint signatures to use the typed models and changed `body.get(...)` calls to attribute access.

### WR-04: Retry logic retries on business-logic failures, not just transient errors

**Files modified:** `app/services/step_executor.py`
**Commit:** e4fe7e3
**Applied fix:** Changed retry loop to break immediately on business logic failures (when `execute_single_step` returns `success=False`). Only transient errors (`asyncio.TimeoutError` and generic exceptions) continue to trigger retries. Added `step_business_failure_no_retry` warning log for visibility.

### WR-05: `sync_components` endpoint leaks internal exception details to client

**Files modified:** `app/admin/schemes.py`
**Commit:** 5165252
**Applied fix:** Added `structlog` logger to the module. Changed the exception handler to log the full error server-side and return a generic message ("组件同步失败，请查看服务日志") instead of including the raw exception string in the HTTP response.

### WR-06: Migration auto-migration combines header and entry mappings into single field_mapping

**Files modified:** `alembic/versions/e77456976e26_add_phase6_tables.py`
**Commit:** 6cd9936
**Applied fix:** Added `logging` import and module-level logger. Before merging `entry_mapping` into `combined_mapping`, the code now checks for key collisions between `header_mapping` and `entry_mapping` and logs a warning for each collision, making data loss during migration visible in server logs.

### WR-07: `scheme_steps` missing unique constraint on (scheme_id, step_order)

**Files modified:** `alembic/versions/f9a12b34c567_add_unique_constraint_scheme_steps_order.py` (new file)
**Commit:** 488a08e
**Applied fix:** Created a follow-up Alembic migration that adds `UniqueConstraint('scheme_id', 'step_order', name='uq_scheme_steps_scheme_order')` to the `scheme_steps` table, preventing duplicate step_order values within the same scheme.

---

_Fixed: 2026-04-27T12:45:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
