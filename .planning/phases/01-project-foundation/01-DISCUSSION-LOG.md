# Phase 1: Project Foundation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-20
**Phase:** 01-project-foundation
**Areas discussed:** Directory layout, Config management, Logging design, Health check & API conventions

---

## Directory Layout

| Option | Description | Selected |
|--------|-------------|----------|
| app/ package | Standard FastAPI convention, clean import paths | ✓ |
| Flat structure | main.py at root, top-level packages | |
| src/ prefix | src/yida_kingdee_middleware/, enterprise style | |

**User's choice:** app/ package (recommended)
**Notes:** Also chose app/main.py entry point, app/core/config.py for config, tests/ at root

---

## Config Management

| Option | Description | Selected |
|--------|-------------|----------|
| Single Settings class | One BaseSettings with all fields, flat and simple | ✓ |
| Grouped config classes | KingdeeConfig, DingTalkConfig, etc. | |

**User's choice:** Single Settings class (recommended)
**Notes:** Strict validation (crash on missing), .env.example with comments, all known vars upfront

---

## Logging Design

| Option | Description | Selected |
|--------|-------------|----------|
| JSON structured | Every log line is valid JSON | ✓ |
| Dev/Prod dual format | Colored text in dev, JSON in production | |

**User's choice:** JSON structured (recommended)
**Notes:** Standard fields (timestamp/level/method/path/status_code/duration_ms), ASGI middleware auto-logging, standard log levels

---

## Health Check & API Conventions

| Option | Description | Selected |
|--------|-------------|----------|
| Simple ping | GET /health returns {"status": "ok"} | ✓ |
| Detailed health info | Status + version + uptime + timestamp | |
| Liveness + readiness | K8s-style separate probes | |

**User's choice:** Simple ping (recommended)
**Notes:** /api/ prefix for all routes, skip CORS middleware (server-to-server only)

---

## Claude's Discretion

- .env.example formatting and comment style
- Logging library choice (structlog vs stdlib json formatter)
- Middleware implementation details
- requirements.txt / pyproject.toml formatting

## Deferred Ideas

None — discussion stayed within phase scope
