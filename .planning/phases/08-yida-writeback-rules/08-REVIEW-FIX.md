---
phase: 08-yida-writeback-rules
fixed_at: 2026-05-28T12:30:00Z
review_path: .planning/phases/08-yida-writeback-rules/08-REVIEW.md
iteration: 1
findings_in_scope: 7
fixed: 5
skipped: 2
status: partial
---

# Phase 08: Code Review Fix Report

**Fixed at:** 2026-05-28T12:30:00Z
**Source review:** .planning/phases/08-yida-writeback-rules/08-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 7
- Fixed: 5
- Skipped: 2

## Fixed Issues

### CR-01: Webhook token logged in plaintext

**Files modified:** `app/routers/yida_writeback.py`
**Commit:** e7fe328
**Applied fix:** Redacted webhook token to first 8 chars + "..." in both INFO log at line 107 and WARNING log at line 123. The token is no longer logged in full.

### CR-02: Full YiDa callback payload logged on error

**Files modified:** `app/routers/yida_writeback.py`
**Commit:** a44796d
**Applied fix:** Replaced `payload=payload` with `payload_keys=list(payload.keys())` and `event_data_keys=list(...)` to log only key names, not PII values.

### WR-01: `lazy="selectin"` on WritebackRule.logs eagerly loads ALL logs

**Files modified:** `app/db/models.py`, `app/admin/writeback_rules.py`
**Commit:** de909eb
**Applied fix:** Changed `lazy="selectin"` to `lazy="noload"` on the `WritebackRule.logs` relationship. Updated the list endpoint to use a `SELECT COUNT(*)` scalar subquery for `log_count` instead of loading all log rows. Updated `_writeback_rule_to_dict` to accept an optional `log_count` parameter.

### WR-02: Migration downgrade does not guard with existence checks

**Files modified:** `alembic/versions/d8a9c0e1f234_add_writeback_tables.py`
**Commit:** 1792811
**Applied fix:** Wrapped `downgrade()` body in `_table_exists()` guards for both `writeback_logs` and `writeback_rules` tables, matching the pattern used in `upgrade()`.

### WR-03: `WritebackRuleCreate` model does not accept `is_active`

**Files modified:** `app/admin/writeback_rules.py`
**Commit:** fc9b0a3
**Applied fix:** Added `is_active: bool = True` field to `WritebackRuleCreate` Pydantic model so the frontend form value is properly accepted by the API instead of silently ignored.

## Skipped Issues

### WR-04: `_is_approval_agree` too broad

**File:** `app/routers/yida_writeback.py:73`
**Reason:** skipped: fix already applied -- the function already restricts to `("agree", "agreeapproval")` exactly as suggested
**Original issue:** `_is_approval_agree` matches "complete" and "approved" broadly -- may trigger on unintended events

### WR-05: Frontend search input unwired

**File:** `app/frontend/src/pages/WritebackRules/List.tsx:406-409`
**Reason:** skipped: fix already applied -- the `<Input.Search>` component already has `onSearch` and `onChange` handlers wired to filter the rules list
**Original issue:** Frontend search input is unwired -- no `onSearch` handler

---

_Fixed: 2026-05-28T12:30:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
