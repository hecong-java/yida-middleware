---
phase: 07-configurable-kingdee-api-paths
plan: 05
subsystem: frontend
tags: [refactor, frontend, scheme-form, redirect]
dependency_graph:
  requires: [07-04]
  provides: [simplified-frontend-scheme-pages]
  affects: [Create.tsx, List.tsx, Mappings.tsx]
tech_stack:
  added: []
  patterns: [client-side-redirect, form-simplification]
key_files:
  created: []
  modified:
    - app/frontend/src/pages/Schemes/Create.tsx
    - app/frontend/src/pages/Schemes/List.tsx
    - app/frontend/src/pages/Schemes/Mappings.tsx
decisions:
  - Mappings page converted to redirect with info message instead of 404
  - Actions column reduced from 300px to 240px after removing mappings button
metrics:
  duration: 4min
  completed: "2026-04-28"
  tasks: 1
  files: 3
---

# Phase 07 Plan 05: Simplify Frontend Scheme Pages Summary

Simplified frontend scheme pages to match backend model changes: removed all Kingdee config from Create form, removed Kingdee API path column and mappings button from List, converted Mappings page to a redirect to Steps.

## Tasks Completed

| Task | Name | Commit | Files Modified |
|------|------|--------|----------------|
| 1 | Simplify Create.tsx, List.tsx, Mappings.tsx | 3c04e90 | Create.tsx, List.tsx, Mappings.tsx |

## Changes Made

### Task 1: Simplify Frontend Scheme Pages (3c04e90)

**Create.tsx:**
- Removed `ConstantField` interface, `kingdee_api_path`, `org_number`, `constant_fields`, `entry_constant_fields` from `SchemeFormValues`
- Removed `MinusCircleOutlined`, `PlusOutlined` imports (no longer needed)
- Simplified `fetchScheme` to direct `form.setFieldsValue(data)` instead of mapping constant fields
- Simplified `onFinish` to spread values directly without constant field processing
- Removed `kingdee_api_path` from form initial values
- Deleted "金蝶配置" section (API path, org number fields)
- Deleted "固定字段（主表）" Form.List section
- Deleted "固定字段（明细行）" Form.List section
- Kept only "基本信息" and "宜搭配置" sections

**List.tsx:**
- Removed `kingdee_api_path: string` from Scheme interface
- Removed "金蝶 API 路径" table column
- Removed "字段映射" navigation button from actions
- Reduced actions column width from 300 to 240
- Actions now: 编辑, 步骤配置, 删除

**Mappings.tsx:**
- Replaced entire complex mapping UI (433 lines) with simple redirect component (14 lines)
- Shows `message.info` notification that field mappings moved to step level
- Uses `Navigate` component to redirect to `/schemes/${id}/steps`

## Deviations from Plan

None - plan executed exactly as written.

## Verification Results

| Check | Expected | Actual |
|-------|----------|--------|
| Create.tsx kingdee/constant refs | 0 | 0 |
| Create.tsx "金蝶配置" refs | 0 | 0 |
| Create.tsx "基本信息" divider | Present | Present |
| Create.tsx "宜搭配置" divider | Present | Present |
| List.tsx kingdee_api_path refs | 0 | 0 |
| List.tsx "字段映射" refs | 0 | 0 |
| Mappings.tsx Navigate refs | >= 1 | 1 |

## Files Summary

| File | Lines Changed | Direction |
|------|---------------|-----------|
| Create.tsx | ~130 removed | Simplified form |
| List.tsx | ~10 removed | Removed column and button |
| Mappings.tsx | ~420 removed, 14 added | Replaced with redirect |

## Self-Check: PASSED

All files exist, commit 3c04e90 verified in git log.
