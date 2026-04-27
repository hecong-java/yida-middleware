---
phase: 06-yida-component-mapping
plan: 01
subsystem: database
tags: [sqlalchemy, alembic, sqlite, orm, migration, seed-data]

# Dependency graph
requires:
  - phase: 05-demo
    provides: "Existing Scheme model with header_mapping/entry_mapping fields and SQLite database"
provides:
  - "Scheme.form_components JSON column for YiDa component definitions"
  - "scheme_steps table for multi-step chain configuration"
  - "kingdee_field_catalog table with 29 seeded purchase order fields"
  - "Alembic migration e77456976e26 with auto-migration of existing schemes"
affects: [06-02, 06-03, 06-04, 06-05, 06-06, 06-07]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Multi-step scheme chain: SchemeStep model with trigger_type/target_type pattern"
    - "Field catalog seeding: bulk_insert with categorized header/entry fields"

key-files:
  created:
    - alembic/versions/e77456976e26_add_phase6_tables.py
  modified:
    - app/db/models.py

key-decisions:
  - "Used server_default='{}' for form_components column to ensure backward compatibility"
  - "Combined header_mapping + entry_mapping into single field_mapping during auto-migration"
  - "Merged constant_fields + entry_constant_fields + entry_org_fields into step constant_fields"

patterns-established:
  - "SchemeStep trigger/target type taxonomy: yida_trigger, kingdee_webhook, kingdee_query, yida_query / kingdee_api, yida_writeback"
  - "KingdeeFieldCatalog category split: header vs entry with is_constant flag"

requirements-completed: [D-03, D-12, D-13, D-15, D-21, D-35, D-36, D-37]

# Metrics
duration: 4min
completed: 2026-04-27
---

# Phase 6 Plan 1: Database Schema Foundation Summary

**Added SchemeStep and KingdeeFieldCatalog ORM models, form_components JSON column on Scheme, Alembic migration with 29-field seed catalog and auto-migration of existing schemes to one-step entries**

## Performance

- **Duration:** 4 min
- **Started:** 2026-04-27T01:10:46Z
- **Completed:** 2026-04-27T01:15:15Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- Extended Scheme model with form_components JSON column and steps relationship for dynamic YiDa component metadata storage
- Created SchemeStep model with full multi-step chain configuration (trigger_type, target_type, field_mapping, response_mapping)
- Created KingdeeFieldCatalog model and seeded 29 purchase order fields (15 header + 14 entry) derived from transform.py hardcoded maps
- Alembic migration auto-migrates existing single-step schemes into one-step scheme_steps entries with merged mappings

## Task Commits

Each task was committed atomically:

1. **Task 1: Add new ORM models and extend Scheme** - `566f670` (feat)
2. **Task 2: Create Alembic migration with seed data and auto-migration** - `ae5b7b9` (feat)

## Files Created/Modified
- `app/db/models.py` - Added form_components column to Scheme, SchemeStep model, KingdeeFieldCatalog model
- `alembic/versions/e77456976e26_add_phase6_tables.py` - Migration creating scheme_steps and kingdee_field_catalog tables, adding form_components column, seeding 29 catalog fields, auto-migrating existing schemes

## Decisions Made
- Used server_default='{}' for the new form_components JSON column so existing rows default to empty dict without requiring a data backfill step
- Combined header_mapping and entry_mapping into a single field_mapping dict during auto-migration, preserving all existing mapping data in the new step structure
- Merged constant_fields + entry_constant_fields + entry_org_fields (with org_number value substitution) into the step's constant_fields for a unified configuration model

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Worktree lacked .env file, requiring creation from .env.example for import verification. Also needed to add KINGDEE_USERNAME and KINGDEE_ACCOUNT_ID env vars (newer fields not in .env.example). This is a pre-existing environment setup issue, not a code defect.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Database schema foundation is complete for all Phase 6 plans
- scheme_steps table ready for Plan 02 (YiDa component query API) and Plan 03 (field mapping CRUD)
- kingdee_field_catalog seed data ready for Plan 04 (field catalog API) and Plan 05 (mapping UI enhancement)
- form_components column ready for Plan 02 to store queried YiDa component definitions

---
*Phase: 06-yida-component-mapping*
*Completed: 2026-04-27*

## Self-Check: PASSED

- FOUND: app/db/models.py
- FOUND: alembic/versions/e77456976e26_add_phase6_tables.py
- FOUND: .planning/phases/06-/06-01-SUMMARY.md
- FOUND: commit 566f670
- FOUND: commit ae5b7b9
