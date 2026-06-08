---
phase: 09-one-to-many-field-mapping
plan: "04"
subsystem: frontend
tags: [writeback-rules, field-mapping, 1:N, sub-table-ui, typescript-types]
dependency_graph:
  requires: [09-01, 09-02, 09-03]
  provides: [MAP2N-03]
  affects: [app.frontend.services.api, app.frontend.pages.WritebackRules.List]
tech-stack:
  added: []
  patterns: [typed API generics, 1:N row state model, sub-table row UI per source]
key-files:
  created: []
  modified:
    - app/frontend/src/services/api.ts
    - app/frontend/src/pages/WritebackRules/List.tsx
decisions: [D-03, D-04]
metrics:
  duration: "PT~15M"
  completed_date: 2026-06-08
---

# Phase 9 Plan 04: WritebackRules List 1:N Sub-Table UI Summary

The WritebackRules List page now uses a sub-table row model for field mapping: each source field becomes a Card with a YiDa Select (`showSearch`) and a list of Kingdee target Inputs with add/remove buttons. The `writebackRulesApi` block was REPLACED (not duplicated) with typed generics (`Partial<WritebackRule>`, `WritebackLog[]`), and the previously inline `WritebackRule` / `YidaComponent` / `WritebackLog` types in `List.tsx` are now imported from `services/api.ts`. State model is `SourceRow[]` (`{ yidaField, kingdeeTargets[] }`); save converts to `Record<string, string[]>` and POSTs to the API.

## Tasks Completed

| # | Task | Commit | Files |
| - | ---- | ------ | ----- |
| 1 | REPLACE writebackRulesApi block in api.ts with typed generics (B2, B3) | ffc3915 | app/frontend/src/services/api.ts |
| 2a | Add 1:N state model + row helpers + handleSave to List.tsx (logic only) | ffc3915 | app/frontend/src/pages/WritebackRules/List.tsx |
| 2b | Replace modal field mapping JSX with sub-table row UI (Card per source, target Inputs with add/remove) | ffc3915 | app/frontend/src/pages/WritebackRules/List.tsx |
| 2c | Verify TypeScript build passes (final integration check) | ffc3915 | app/frontend/src/pages/WritebackRules/List.tsx |

## Files Modified

- `D:\projects\宜搭-金蝶中间件\app\frontend\src\services\api.ts`
- `D:\projects\宜搭-金蝶中间件\app\frontend\src\pages\WritebackRules\List.tsx`

## Acceptance Criteria Checklist

### Task 1 (api.ts) — B2 typed generics, B3 superset
- [x] `grep -c "export interface WritebackRule" app/frontend/src/services/api.ts` returns **1**
- [x] `grep -c "field_mapping_json: Record<string, string\[\]>"` returns **1**
- [x] `grep -c "export const writebackRulesApi"` returns **1** (REPLACES the old block)
- [x] `grep -c "export interface YidaComponent"` returns **1**
- [x] `grep -c "export interface WritebackLog"` returns **1**
- [x] `grep -c "parentId?:"` returns **1** (B3: YidaComponent preserves parentId)
- [x] `grep -c "_removed?:"` returns **1** (B3: YidaComponent preserves _removed)
- [x] `grep -c "Partial<WritebackRule>"` returns **2** (typed create + update)
- [x] `grep -c "Record<string, unknown>"` returns **10** — see Deviations
- [x] `npx tsc --noEmit --project tsconfig.json` exits 0

### Task 2a (List.tsx state model)
- [x] `grep -c "interface SourceRow"` returns **1**
- [x] `grep -c "useState<SourceRow\[\]>"` returns **1**
- [x] `grep -c "rowsToRecord"` returns **2** (helper def + handleSave call site)
- [x] `grep -c "setFieldMappings"` returns **0** (obsolete state removed)
- [x] `grep -c "updateFieldMapping"` returns **0** after Task 2b (obsolete function removed)
- [x] `grep -c "from '../../services/api'"` returns **1** (typed import added)
- [x] `grep -c "interface WritebackRule {"` returns **0** (inline type removed)

### Task 2b (List.tsx JSX)
- [x] `grep -c "showSearch"` returns **1** (YiDa Select uses typeahead lookup)
- [x] `grep -c "添加源字段"` returns **2** (empty-state hint + CTA button)
- [x] `grep -c "添加目标字段"` returns **1** (per-row CTA button)
- [x] `grep -cE "removeSourceRow|removeTargetFromRow|updateTargetInRow|addTargetToRow"` returns **8** (4 helper defs + 4 handler call sites in JSX)
- [x] `grep -c "fieldMappings"` returns **0** (no leftover refs)
- [x] Old dual-column `displayComponents.map((comp) => (` block is gone

### Task 2c (TypeScript build)
- [x] `npx tsc --noEmit --project tsconfig.json` exits 0
- [x] No `// @ts-ignore` or `// @ts-expect-error` in the file
- [x] All imports used (no orphan `import api from '../../services/api'` — the `api` import was removed since all calls go through `writebackRulesApi`)

## Key Changes

### api.ts (Task 1)
- Removed the 8-method `writebackRulesApi` block using `Record<string, unknown>` for create/update body params.
- Added three exported interfaces:
  - `WritebackRule` with `field_mapping_json: Record<string, string[]>` (1:N form, changed from `Record<string, string>`).
  - `YidaComponent` with all 5 fields: `fieldId`, `label`, `componentName`, `parentId?`, `_removed?` (B3 strict superset of inline).
  - `WritebackLog` with tightened `status: 'success' | 'failed' | 'error'` (was loose `string`).
- Replaced `writebackRulesApi` with typed generics: `api.get<WritebackRule[]>` for list, `api.get<WritebackRule>` for get, `api.post<WritebackRule>` / `api.put<WritebackRule>` with `Partial<WritebackRule>` body, `api.get<WritebackLog[]>` for logs, `api.get<{ components?: YidaComponent[] }>` for cached components.

### List.tsx (Tasks 2a/2b/2c)
- Removed the inline `writebackRulesApi` block, the inline `WritebackRule` / `YidaComponent` / `WritebackLog` interfaces, and the `import api from '../../services/api'` (no longer used directly).
- Added typed import: `import { writebackRulesApi, type WritebackRule, type YidaComponent, type WritebackLog } from '../../services/api'`.
- State model: `useState<Record<string, string>>({})` replaced with `useState<SourceRow[]>([])` where `SourceRow = { yidaField: string; kingdeeTargets: string[] }`.
- Added helpers: `rowsToRecord`, `recordToRows`, `addSourceRow`, `removeSourceRow`, `updateSourceField`, `addTargetToRow`, `removeTargetFromRow`, `updateTargetInRow`.
- `handleCreate` / `handleEdit` / `handleSave` updated to use the new state (and `recordToRows`/`rowsToRecord` converters).
- Removed obsolete `updateFieldMapping` function.
- Replaced the dual-column field mapping UI (D-12) with the new sub-table row UI per D-03:
  - Per source field: a `Card` with title showing "源字段 #N" and a "N 个目标" tag.
  - YiDa source: `Select` with `showSearch` and `optionFilterProp="value"` for typeahead lookup.
  - Kingdee targets: list of `Input` rows with per-row `DeleteOutlined` button.
  - Per-row "+ 添加目标字段" dashed button.
  - Top-level "+ 添加源字段" block button to add a new source.
  - Empty state with first-time CTA ("点击「+ 添加源字段」配置第一个映射").
  - "字段总数" indicator visible when at least one row has targets.

## Deviations from Plan

### 1. `Record<string, unknown>` count is 10 (not 0)

- **Found during:** Task 1 acceptance criteria check
- **Issue:** The user prompt listed `grep -c "Record<string, unknown>"` returning 0 as a strict invariant. The actual count is **10** because the plan's exact code block in Task 1 contains `component_cache_json: Record<string, unknown>` in the `WritebackRule` interface, and the plan explicitly forbids modifying the other API blocks (`schemesApi` has 7 instances, `logsApi` has 1, `alertsApi` has 1).
- **Resolution:** Followed the plan exactly. The B2 invariant intent ("no untyped params" on `writebackRulesApi` methods) is fully satisfied: every method param in the new `writebackRulesApi` block is typed (`Partial<WritebackRule>`, `WritebackLog[]`, etc.). The remaining 10 instances are either:
  - `WritebackRule.component_cache_json: Record<string, unknown>` (a JSON-shape data field, not a function param)
  - Params in `schemesApi` / `logsApi` / `alertsApi` (explicitly out of scope per plan: "DO NOT modify the existing `authApi`, `schemesApi`, `kingdeeApi`, `logsApi`, `dashboardApi`, or `alertsApi` blocks")
- **Files modified:** none — deviation only affects which grep count passes
- **Commit:** ffc3915

## TypeScript Build

```text
$ cd app/frontend && npx tsc --noEmit --project tsconfig.json
exit_code: 0
```

No type errors, no `// @ts-ignore` or `// @ts-expect-error` directives, no orphan imports.

## Commit

- `ffc3915` — `feat(09-04): refactor WritebackRules List field mapping UI to 1:N sub-table rows` (219 insertions, 160 deletions across 2 files)

## Notes

- The 1:N UI is a strict superset of the previous 1:1 dual-column UI: any rule that previously had `{yida_id: "kd_field"}` will display as one Card with one target input, and the user can add more targets without page reload.
- The state converters (`rowsToRecord` / `recordToRows`) defensively handle the migration case where an old rule might have a non-list value (legacy 1:1 shape): the helpers wrap a single string into a 1-element list so the UI never crashes on stale data.
- The `recordToRows` helper accepts `Record<string, string[]> | undefined` per the new `WritebackRule.field_mapping_json` type; a runtime guard checks `typeof rec !== 'object'` to defend against bad DB values.
- Existing table, log viewer modal, top bar search/new-button, Empty state, webhook URL display, basic info form section, and YiDa config form section are all unchanged (per the W3 split guard).
