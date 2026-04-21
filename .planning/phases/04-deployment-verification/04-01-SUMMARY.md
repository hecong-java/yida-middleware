---
phase: 04-deployment-verification
plan: 01
subsystem: infra
tags: [systemd, uvicorn, logrotate, nginx, logging, rotatatingfilehandler]

# Dependency graph
requires:
  - phase: 03-data-flow-engine
    provides: Complete FastAPI application with all endpoints and services
provides:
  - Systemd service unit for managed Uvicorn process (www-data, Restart=on-failure)
  - Dual-write logging (stdout/journald + RotatingFileHandler to /var/log/yida-kingdee/)
  - Logrotate config with copytruncate for Python file handles
  - Idempotent server setup script
affects: [04-deployment-verification, production-deployment]

# Tech tracking
tech-stack:
  added: []
  patterns: [dual-write-logging, systemd-service-unit, logrotate-copytruncate]

key-files:
  created:
    - deploy/yida-kingdee.service
    - deploy/logrotate.conf
    - deploy/setup.sh
  modified:
    - app/core/logging.py
    - app/core/config.py
    - app/main.py
    - .env.example

key-decisions:
  - "No EnvironmentFile in systemd unit -- Pydantic BaseSettings reads .env from WorkingDirectory (avoids format mismatch)"
  - "RotatingFileHandler (10MB, 5 backups) inside app for in-process rotation + logrotate with copytruncate as OS-level backup"
  - "LOG_DIR empty by default -- backward compatible, no file handler in dev/test"

patterns-established:
  - "Dual-write logging: stdout handler always active, file handler conditional on LOG_DIR config"
  - "Deployment files in deploy/ directory: service unit, logrotate conf, setup script"

requirements-completed: [DEPL-01, DEPL-02]

# Metrics
duration: 4min
completed: 2026-04-21
---

# Phase 04 Plan 01: Deployment Infrastructure Summary

**Systemd service unit with www-data user + dual-write logging via RotatingFileHandler + logrotate with copytruncate**

## Performance

- **Duration:** 4 min
- **Started:** 2026-04-21T08:40:40Z
- **Completed:** 2026-04-21T08:45:05Z
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments
- Systemd service unit runs Uvicorn as www-data on 127.0.0.1:8000 with Restart=on-failure, PrivateTmp, NoNewPrivileges
- Dual-write logging module: stdout (journald) + RotatingFileHandler (10MB, 5 backups) when LOG_DIR is set
- Logrotate config with copytruncate handles Python open file handles
- Idempotent setup script that installs deps, creates dirs, copies configs, enables service (does NOT auto-start)

## Task Commits

Each task was committed atomically:

1. **Task 1: Create Systemd service unit, logrotate config, and server setup script** - `6d12b9b` (feat)
2. **Task 2: Extend logging module for dual-write (stdout + file)** - `f7e10e2` (feat)

## Files Created/Modified
- `deploy/yida-kingdee.service` - Systemd service unit for Uvicorn ASGI process
- `deploy/logrotate.conf` - Log rotation config for /var/log/yida-kingdee/
- `deploy/setup.sh` - Idempotent server setup script (install deps, dirs, perms, enable service)
- `app/core/logging.py` - Added RotatingFileHandler conditional on log_dir parameter
- `app/core/config.py` - Added LOG_DIR setting (empty default = disabled)
- `app/main.py` - Passes settings.LOG_DIR to setup_logging
- `.env.example` - Documents LOG_DIR option (commented out)

## Decisions Made
- No EnvironmentFile in systemd unit -- Pydantic BaseSettings reads .env from WorkingDirectory automatically, avoids systemd/.env format mismatch (per research Pitfall 1)
- RotatingFileHandler inside the app (10MB x 5 backups) provides in-process rotation; logrotate with copytruncate is an additional OS-level safety net
- LOG_DIR defaults to empty string -- when empty, no file handler is created, preserving backward compatibility for local development and test environments

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required. The setup.sh script is provided for server provisioning but must be run manually by the user.

## Next Phase Readiness
- Deployment infrastructure files ready for Plan 02 (Nginx config + integration testing)
- Service unit references Uvicorn command matching pyproject.toml dependency
- Logging module ready for production dual-write (just set LOG_DIR in .env)
- All 47 existing tests pass with no regressions

## Self-Check: PASSED

- All 8 created/modified files verified present on disk
- Both task commits (6d12b9b, f7e10e2) found in git log
- All 47 existing tests pass with no regressions

---
*Phase: 04-deployment-verification*
*Completed: 2026-04-21*
