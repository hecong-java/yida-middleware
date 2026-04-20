# Phase 1: Project Foundation - Context

**Gathered:** 2026-04-20
**Status:** Ready for planning

<domain>
## Phase Boundary

Create a running FastAPI application with configuration management and structured logging ready for feature development. Covers project scaffolding (SETUP-01), config management (SETUP-02), and request/response logging (SETUP-03). Authentication and data flow are separate phases.

</domain>

<decisions>
## Implementation Decisions

### Directory Layout
- **D-01:** Use `app/` package structure — `app/main.py` as ASGI entry point, sub-packages: `app/routers/`, `app/services/`, `app/auth/`, `app/models/`, `app/utils/`, `app/core/`
- **D-02:** Config logic in `app/core/config.py` using Pydantic BaseSettings — single source of truth
- **D-03:** `tests/` directory at project root, mirroring `app/` structure (e.g., `tests/test_health.py`, `tests/test_config.py`)

### Config Management
- **D-04:** Single unified `Settings` class (Pydantic BaseSettings) — not split into per-integration classes
- **D-05:** Create `.env.example` with all variable names, placeholder values, and comments explaining each
- **D-06:** Strict validation — app crashes on startup if any required env var is missing (fail-fast)
- **D-07:** Define all known config values upfront: API_KEY, KINGDEE_HOST, KINGDEE_APP_ID, KINGDEE_APP_SECRET, DINGTALK_APP_KEY, DINGTALK_APP_SECRET, DINGTALK_HOST, YIDA_HOST, LOG_LEVEL, SERVER_PORT

### Logging Design
- **D-08:** JSON structured log output — every log line is valid JSON
- **D-09:** Standard fields per log entry: timestamp, level, method, path, status_code, duration_ms
- **D-10:** ASGI logging middleware — auto-intercepts all requests, logs method/path/status/duration with zero manual effort per route
- **D-11:** Standard log levels: INFO for requests/responses, WARNING for auth failures, ERROR for exceptions, DEBUG for detailed debugging

### Health Check & API Conventions
- **D-12:** `GET /health` returns `{"status": "ok"}` — simple ping, no version/uptime info
- **D-13:** All API routes use `/api/` prefix (consistent with Phase 3 endpoint `/api/purchase-order/sync`)
- **D-14:** Skip CORS middleware — YiDa connectors call server-to-server, not from browsers

### Claude's Discretion
- Exact .env.example formatting and comment style
- Logging library choice (structlog vs stdlib json formatter)
- Middleware implementation details
- requirements.txt / pyproject.toml formatting

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Constraints
- `.planning/PROJECT.md` — Tech stack constraints (Python 3.10+, FastAPI, httpx, Pydantic), deployment target, authentication scheme
- `.planning/REQUIREMENTS.md` — SETUP-01, SETUP-02, SETUP-03 acceptance criteria
- `项目立项与技术方案.md` — Original technical proposal with architecture decisions

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- No existing code — greenfield project

### Established Patterns
- No established patterns yet — Phase 1 establishes them

### Integration Points
- Future phases will add routers (Phase 3 endpoint), auth modules (Phase 2 tokens), and services (Phase 3 data flow)
- Directory structure must accommodate these future modules

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches following FastAPI best practices.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-project-foundation*
*Context gathered: 2026-04-20*
