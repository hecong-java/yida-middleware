---
phase: "08-yida-writeback-rules"
plan: "05"
subsystem: frontend
tags: [writeback-rules, frontend, react, ant-design]
dependency_graph:
  requires:
    - "08-04"  # Route and API already exist
  provides:
    - "WR-04"  # 回写规则列表页与表单编辑
  affects:
    - "app/frontend/src/pages/WritebackRules/List.tsx"
tech_stack:
  added:
    - React 18
    - Ant Design 5.x (Modal, Form, Table, Switch, Card, Tooltip, Divider)
    - TypeScript
  patterns:
    - Modal-based Create/Edit (D-11)
    - Dual-column field mapping layout (D-12)
    - Copy-to-clipboard for webhook URL
    - Log viewer modal pattern
key_files:
  created:
    - "app/frontend/src/pages/WritebackRules/List.tsx"
  modified:
    - "app/frontend/src/App.tsx"  # Route added in 08-04
decisions:
  - id: "D-11"
    desc: "List page + modal edit (Modal-based Create/Edit in the list page)"
  - id: "D-12"
    desc: "Left-right dual-column mapping layout: left = Yida fields, right = fixed value input"
metrics:
  duration_minutes: 10
  completed_date: "2026-05-28"
  tasks_completed: 1
  files_touched: 1
---

# Phase 08 Plan 05: WritebackRules List Page - Summary

**Wave:** 4
**Status:** Complete

## Objective

Build the frontend WritebackRules list page with modal editor and left-right dual-column field mapping UI (D-11, D-12).

## One-liner

Implement WritebackRules List page at `/admin/writeback-rules` with table, modal editor, dual-column field mapping, webhook URL copy, and log viewer.

## What Was Built

### Files Created/Modified

| File | Change | Description |
|------|--------|-------------|
| `app/frontend/src/pages/WritebackRules/List.tsx` | Created (672 lines) | Complete list page with all features |
| `app/frontend/src/App.tsx` | Route added | Route `/writeback-rules` added (done in 08-04) |

### Features Implemented

1. **List Table (6 columns + actions)**
   - `name` (规则名称)
   - `yida_form_uuid` (宜搭表单 UUID)
   - `webhook_url` (回调地址) with CopyToClipboard button
   - `is_active` (状态) - Tag green/red
   - `log_count` (日志数)
   - `updated_at` (更新时间)
   - 操作: [编辑, 日志, 删除]

2. **Top Bar**
   - Search input (placeholder "搜索规则名称")
   - "新建规则" button (opens modal)

3. **Create/Edit Modal (width 760px)**
   - Section 1: 基本信息 (name, is_active switch)
   - Section 2: 宜搭配置 (yida_app_type dropdown, yida_form_uuid, yida_system_token, yida_user_id)
   - Section 3: 字段映射 (dual-column layout)
   - Webhook URL display with copy button (shown when editing existing rule)

4. **Dual-Column Field Mapping (D-12)**
   - "同步宜搭组件" button calls `writebackRulesApi.syncComponents()` then `getComponents()`
   - Components displayed in Card with 3 columns: 宜搭字段 | 字段ID | 固定值
   - Each row: component label (left, truncated), fieldId (middle, monospace), Input for fixed value (right)
   - Mappings stored as `{fieldId: "固定值"}` Record
   - Empty state shows FileTextOutlined icon with placeholder text

5. **Log Viewer Modal (width 900px)**
   - Table with columns: 触发时间, 表单实例ID, 状态, 更新字段, API响应
   - Status Tag: green=success, red=failed, orange=error
   - Tooltip for JSON display of `updated_fields` and `api_response`

6. **CRUD Operations**
   - `fetchRules` on mount and after save/delete
   - `handleCreate` - open empty modal, clear state
   - `handleEdit` - load form values and cached components
   - `handleSave` - create or update with field_mapping_json
   - `handleDelete` - logical delete (is_active=False)
   - `handleSyncComponents` - sync + load
   - `handleViewLogs` - fetch and display logs

7. **Webhook URL Copy**
   - Copy button in table row and in modal
   - Uses `window.location.origin + url` for full URL

## Verification

- TypeScript compilation: `npx tsc --noEmit` passes with no errors
- Route registered at `/admin/writeback-rules` via App.tsx (added in 08-04)
- API functions: `writebackRulesApi.list/get/create/update/delete/getLogs/syncComponents/getComponents`

## Deviations from Plan

None - plan executed exactly as written.

## Commits

| Hash | Message |
|------|---------|
| `3e9b0d1` | feat(08): implement WritebackRules List page with modal editor and dual-column field mapping |

## Self-Check

- [x] List page created with Table (6 columns + actions)
- [x] Create/Edit modal with basic info, Yida config, field mapping sections
- [x] Dual-column field mapping UI (D-12) loads Yida components and allows fixed-value mapping
- [x] Webhook URL with copy button
- [x] Log viewer modal showing WritebackLog entries
- [x] All CRUD operations wired to writebackRulesApi
- [x] TypeScript compilation passes with no errors