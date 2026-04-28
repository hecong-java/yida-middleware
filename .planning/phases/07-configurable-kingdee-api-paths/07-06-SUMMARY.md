---
phase: "07"
plan: "06"
subsystem: frontend
tags: [steps-editor, field-mapping, api-configuration]
dependency_graph:
  requires: [07-02]
  provides: [steps-ui-new-fields]
  affects: [Steps.tsx]
tech_stack:
  added: []
  patterns: [Record<string,string>-to-list conversion for new field types]
key_files:
  created: []
  modified:
    - app/frontend/src/pages/Schemes/Steps.tsx
decisions:
  - New fields (entry_constant_fields, entry_org_fields, extra_headers) only visible when target_type is kingdee_api
  - http_method selector visible for all step types, defaulting to POST
  - target_api_path validated as required only for kingdee_api steps on save
metrics:
  duration: 4min
  completed: "2026-04-28T08:23:26Z"
  tasks: 1
  files: 1
---

# Phase 07 Plan 06: Extend Step Editor for New Fields Summary

Extended the Steps.tsx step editor to support 4 new fields added by backend Plan 07-02: entry_constant_fields, entry_org_fields, extra_headers, and http_method. Added API Configuration section with required target_api_path validation and HTTP method selector. Added three new FieldMappingList sections conditionally visible for kingdee_api steps.

## Changes Made

### app/frontend/src/pages/Schemes/Steps.tsx

**SchemeStep interface:** Added 4 new typed fields after `entry_id_yida_field`:
- `entry_constant_fields: Record<string, string>` (D-19) -- constant key-value pairs for entry rows
- `entry_org_fields: Record<string, string>` (D-20) -- org field mappings for entry rows
- `extra_headers: Record<string, string>` (D-21) -- custom HTTP headers
- `http_method: string` (D-22) -- HTTP verb selector

**addStep defaults:** New steps now include `entry_constant_fields: {}`, `entry_org_fields: {}`, `extra_headers: {}`, `http_method: 'POST'`.

**handleSave validation:** Before saving, validates that every `kingdee_api` step has a non-empty `target_api_path`. Shows error message with step name on failure.

**renderStepConfig -- API Configuration section:** Replaced the old inline target_api_path input with a structured "API 配置" divider section containing:
- `target_api_path` input (required, empty placeholder) -- only shown for kingdee_api steps
- `http_method` select dropdown (POST/GET/PUT/PATCH/DELETE) -- shown for all steps

**renderStepConfig -- 3 new FieldMappingList sections** (kingdee_api only):
- "明细行固定字段" using `entry_constant_fields`
- "组织字段映射" using `entry_org_fields`
- "自定义请求头" using `extra_headers`

**FieldMappingList component:** Extended with optional `addButtonText` prop. Priority chain: `addButtonText || (keyLabel ? '添加响应字段' : '添加映射')`.

## Deviations from Plan

None -- plan executed exactly as written.

## Verification Results

| Check | Expected | Actual |
|-------|----------|--------|
| New fields in SchemeStep interface | 4 fields | 4 fields (16 occurrences) |
| "API 配置" divider section | Present | Present (2 occurrences -- divider + comment) |
| "明细行固定字段" section | Present | Present (2 occurrences) |
| Default http_method | 'POST' | 1 occurrence |
| target_api_path trim validation | Present | Line 272 |
| addButtonText prop | 3 usages | 3 usages (lines 431, 445, 459) |
| target_api_path placeholder="" | Empty | Line 375 |

## Self-Check: PASSED

- FOUND: app/frontend/src/pages/Schemes/Steps.tsx
- FOUND: .planning/phases/07-configurable-kingdee-api-paths/07-06-SUMMARY.md
- FOUND: commit 7b349f9
