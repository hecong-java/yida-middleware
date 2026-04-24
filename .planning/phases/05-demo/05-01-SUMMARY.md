---
phase: 05-demo
plan: 01
subsystem: database
tags: [sqlalchemy, aiosqlite, alembic, sqlite, orm, async, bcrypt, passlib, pyjwt]

# Dependency graph
requires:
  - phase: 01-foundation
    provides: "FastAPI app structure, config.py Settings pattern, pyproject.toml"
provides:
  - "SQLAlchemy async engine with SQLite WAL mode and busy_timeout"
  - "5 ORM models: Scheme, SyncLog, AdminUser, IdempotencyRecord, AlertConfig"
  - "Alembic async migration runner and initial migration"
  - "init_database() seed function (tables + default admin + AlertConfig singleton)"
  - "get_db FastAPI dependency for session injection"
  - "Extended Settings with DATABASE_URL, JWT_*, DINGTALK_WEBHOOK_*"
affects: [05-02, 05-03, 05-04, 05-05, 05-06]

# Tech tracking
tech-stack:
  added: [sqlalchemy>=2.0, aiosqlite>=0.22, alembic>=1.13, pyjwt>=2.10, bcrypt>=4.0, passlib>=1.7, python-multipart>=0.0.9]
  patterns: [sqlalchemy-async-engine, alembic-async-migration, lifespan-context-manager, bcrypt-password-hashing]

key-files:
  created:
    - app/db/__init__.py
    - app/db/base.py
    - app/db/engine.py
    - app/db/models.py
    - app/db/seed.py
    - alembic.ini
    - alembic/env.py
    - alembic/script.py.mako
    - alembic/versions/ca54f4d15382_initial_tables.py
  modified:
    - app/core/config.py
    - app/main.py
    - pyproject.toml
    - .gitignore

key-decisions:
  - "SQLite WAL mode + busy_timeout=5000 for concurrent read/write (mitigates T-05-04)"
  - "Default admin/admin with must_change_password=True on first login (mitigates T-05-01)"
  - "JWT_SECRET has placeholder default documented for production change (mitigates T-05-02)"
  - "Alembic env.py auto-creates data/ directory from DATABASE_URL before connecting"

patterns-established:
  - "Async engine pattern: create_async_engine with connect_args + WAL PRAGMA event listener"
  - "get_db dependency: async generator with commit/rollback in try/except"
  - "Alembic async migration: async_engine_from_config with NullPool + run_sync"
  - "Database seeding: idempotent init_database() safe to call on every startup"

requirements-completed: [WEB-01, WEB-02, WEB-03, WEB-04, ADV-04]

# Metrics
duration: 16min
completed: 2026-04-24
---

# Phase 05 Plan 01: Database Layer Summary

SQLAlchemy async engine with SQLite WAL mode, 5 ORM models (Scheme, SyncLog, AdminUser, IdempotencyRecord, AlertConfig), Alembic async migrations, and first-run seeding with default admin account and AlertConfig singleton.

## Performance

- **Duration:** 16 min
- **Started:** 2026-04-24T03:03:06Z
- **Completed:** 2026-04-24T03:19:55Z
- **Tasks:** 2
- **Files modified:** 13

## Accomplishments
- Complete app/db/ module with async SQLAlchemy engine, session factory, and get_db dependency
- All 5 ORM models with correct columns, indexes, foreign keys, and JSON fields for mappings
- Alembic async migration runner with auto-generated initial migration creating all tables
- init_database() seed function creating default admin/admin (must_change_password=True) and AlertConfig singleton
- FastAPI lifespan context manager wiring init_database() into app startup

## Task Commits

Each task was committed atomically:

1. **Task 1: Create database module with async engine, all models, and seed** - `d571777` (feat)
2. **Task 2: Configure Alembic with async migration runner and create initial migration** - `2f7eb56` (feat)
3. **Fix: Auto-create data directory in Alembic env.py** - `bf38add` (fix)

## Files Created/Modified
- `app/db/__init__.py` - Re-exports key symbols (get_db, async_engine, all models)
- `app/db/base.py` - DeclarativeBase for ORM models
- `app/db/engine.py` - Async engine with WAL mode, session factory, get_db dependency
- `app/db/models.py` - 5 ORM models: Scheme, SyncLog, AdminUser, IdempotencyRecord, AlertConfig
- `app/db/seed.py` - init_database() creating tables and seeding default admin + AlertConfig
- `app/core/config.py` - Extended with DATABASE_URL, JWT_SECRET, JWT_ALGORITHM, JWT_EXPIRE_MINUTES, DINGTALK_WEBHOOK_URL, DINGTALK_WEBHOOK_SECRET
- `alembic.ini` - Alembic config pointing to async SQLite URL
- `alembic/env.py` - Async migration runner with Base.metadata and data/ auto-creation
- `alembic/script.py.mako` - Standard Alembic migration template
- `alembic/versions/ca54f4d15382_initial_tables.py` - Initial migration creating all 5 tables
- `app/main.py` - Lifespan context manager calling init_database() on startup
- `pyproject.toml` - Added 7 new dependencies (sqlalchemy, aiosqlite, alembic, pyjwt, bcrypt, passlib, python-multipart)
- `.gitignore` - Added data/ directory

## Decisions Made
- SQLite WAL mode + busy_timeout=5000 prevents write lock contention (threat model T-05-04)
- Default admin/admin with must_change_password=True enforced on first login (threat model T-05-01)
- JWT_SECRET has placeholder default "change-me-in-production" documented for production deployment (threat model T-05-02)
- AlertConfig singleton pattern (id=1) ensures only one alert configuration row

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Auto-create data/ directory in Alembic env.py**
- **Found during:** Task 2 (Alembic verification)
- **Issue:** `alembic upgrade head` fails with "unable to open database file" when data/ directory doesn't exist. SQLite requires the parent directory to exist before connecting.
- **Fix:** Added pathlib-based directory extraction from DATABASE_URL and mkdir(parents=True, exist_ok=True) in alembic/env.py before engine creation
- **Files modified:** alembic/env.py
- **Verification:** `alembic upgrade head` succeeds on fresh clone without manual data/ creation
- **Committed in:** bf38add

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Essential fix for migration reliability. No scope creep.

## Issues Encountered
- No .env file in worktree environment caused Settings() to fail during verification -- resolved by creating temporary .env with test values for verification only (not committed)

## User Setup Required
None - no external service configuration required. Database is local SQLite.

## Next Phase Readiness
- Database layer complete, all 5 tables ready for API endpoints
- get_db dependency ready for injection into route handlers
- Scheme model ready for CRUD operations in subsequent plans
- AdminUser model ready for JWT auth implementation (Plan 05-03)
- SyncLog model ready for logging endpoint (Plan 05-05)
- AlertConfig model ready for webhook configuration (Plan 05-06)

---
*Phase: 05-demo*
*Completed: 2026-04-24*

## Self-Check: PASSED

- All 13 files verified present on disk
- All 3 commits (d571777, 2f7eb56, bf38add) verified in git log
