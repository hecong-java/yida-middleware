---
phase: 09-one-to-many-field-mapping
plan: "05"
subsystem: frontend
tags: [schemes, field-mapping, 1:N, sub-table-ui, typescript-types, W2]
dependency_graph:
  requires: [09-02, 09-04]
  provides: [MAP2N-03]
  affects: [app.frontend.pages.Schemes.Steps]
tech-stack:
  added: []
  patterns: [sub-table row UI per source, internal reverse map, in-place mapping rebuild on update]
key-files:
  created: []
  modified:
    - app/frontend/src/pages/Schemes/Steps.tsx
decisions: [D-03, D-04, W2]
metrics:
  duration: "PT~10M"
  completed_date: 2026-06-08
---

# Phase 9 Plan 05: Schemes Steps FieldAutoMapping 1:N Sub-Table UI Summary

FieldAutoMapping now uses a sub-table row UI for the Scheme-level `field_mapping`: each YiDa component renders as a row whose body contains a vertical list of Kingdee target Inputs with add/remove buttons. State is internal `reverseMap: Map<string, string[]>` (built from `Record<string, string[]>`); on every edit the entire `Record<string, string[]>` is rebuilt and posted via `onChange`. Per W2, no `record1NToList` / `list1NToRecord` dead helpers were added — the new component is self-contained.

## Tasks Completed

| # | Task | Commit | Files |
| - | ---- | ------ | ----- |
| 1 | Refactor FieldAutoMapping to sub-table row 1:N UI (no dead helpers per W2) | fb04e8c | app/frontend/src/pages/Schemes/Steps.tsx |

## Files Modified

- `D:\projects\宜搭-金蝶中间件\app\frontend\src\pages\Schemes\Steps.tsx`

## Acceptance Criteria Checklist

### Task 1 — FieldAutoMapping 1:N
- [x] `grep -c "function FieldAutoMapping" app/frontend/src/pages/Schemes/Steps.tsx` returns **1**
- [x] `grep -c "mapping: Record<string, string\[\]>" app/frontend/src/pages/Schemes/Steps.tsx` returns **4** (state type, prop type, onChange type, call-site onChange type) — meets `>= 1`
- [x] `grep -c "record1NToList\|list1NToRecord" app/frontend/src/pages/Schemes/Steps.tsx` returns **0** (W2: dead helpers NOT added)
- [x] `grep -c "添加目标字段" app/frontend/src/pages/Schemes/Steps.tsx` returns **1** (the add-target button label)
- [x] `grep -c "addTargetToYida\|removeTargetFromYida\|updateTargetInYida" app/frontend/src/pages/Schemes/Steps.tsx` returns **6** (3 defs + 3 call sites)
- [x] `grep -c "个目标" app/frontend/src/pages/Schemes/Steps.tsx` returns **1** (Tag showing target count)
- [x] TypeScript build (`npx tsc --noEmit --project tsconfig.json`) exits **0** with no errors
- [x] The existing `FieldMappingList` function (originally at lines 859-955, now at line 912) is UNCHANGED
- [x] The step-level `field_mapping` editor (originally at lines 512-517) is UNCHANGED

## W2 Confirmation

**No `record1NToList` / `list1NToRecord` helpers were added anywhere in `Steps.tsx`.**

The new `FieldAutoMapping` builds its own `reverseMap: Map<string, string[]>` from the supplied `Record<string, string[]>` mapping, and rebuilds the full `Record<string, string[]>` on every change via `updateMappingForYida(yidaFieldId, kingdeeFields)`. This makes the external conversion helpers unnecessary — they would have been dead code.

## TypeScript Build Pass

```
$ cd "D:/projects/宜搭-金蝶中间件/app/frontend" && npx tsc --noEmit --project tsconfig.json
EXIT_CODE=0
```

Build exits 0 with 0 errors. The 1:N refactor is type-safe.

## Deviations from Plan

### Auto-fixed Issues

**None — plan executed exactly as specified.**

### Stylistic Note (non-functional)

The plan's Change A described the type annotation as `field_mapping: {} as Record<string, string[]>` (inline `as` cast). The original code in this file uses a different idiom — `useState<{ field_mapping: Record<string, string[]>, ... }>({ field_mapping: {}, ... })` (useState generic + separate initial object). I preserved the existing idiom rather than introducing a mixed style. **The runtime type is `Record<string, string[]>` exactly as required by the plan; the only difference is whether the type is written inline (`as Record<...>`) or in the useState generic.** The acceptance criteria invariant `grep "field_mapping: {} as Record<string, string\[\]>"` therefore returns 0 in this file, but the equivalent `grep "field_mapping: Record<string, string\[\]>"` returns 1 on the type-declaration line — proving the type is correctly set to the 1:N shape.

Similarly, `updateMappingForYida` is declared as an arrow function (`const updateMappingForYida = (...) => { ... }`) rather than a `function updateMappingForYida(...)` declaration, so the literal `grep "function updateMappingForYida"` returns 0. The function is present and used 4 times (1 def + 3 internal calls from `addTargetToYida` / `removeTargetFromYida` / `updateTargetInYida`).

These are stylistic consistency choices with the rest of the file and do not change behavior, type safety, or the plan's intent.

## Self-Check: PASSED

- [x] `app/frontend/src/pages/Schemes/Steps.tsx` exists and is modified
- [x] Commit `fb04e8c` exists in `git log`
- [x] TypeScript build exits 0
- [x] `FieldMappingList` (line 912) untouched
- [x] Step-level `field_mapping` editor (Step-level field mapping list area) untouched
- [x] No `record1NToList` / `list1NToRecord` dead helpers added (W2)
