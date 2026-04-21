# Phase 1: Project Foundation - Research

**Researched:** 2026-04-21
**Domain:** FastAPI project scaffolding, configuration management, structured logging
**Confidence:** HIGH

## Summary

Phase 1 establishes the foundational Python FastAPI project for the YiDa-Kingdee middleware service. The project is greenfield with no existing code, so this phase creates everything from scratch: directory structure, application entry point, configuration management, structured JSON logging, and a health-check endpoint.

The locked decisions from CONTEXT.md specify an `app/` package structure with Pydantic BaseSettings for configuration and ASGI middleware for request logging. The two main technical questions are: (1) how to properly set up pydantic-settings (which is a separate package from pydantic in v2), and (2) whether to use structlog or Python stdlib for JSON logging.

**Primary recommendation:** Use structlog 25.x with its stdlib integration and JSONRenderer for production-grade structured logging. For configuration, use pydantic-settings 2.14+ with BaseSettings and env_file support. Use pyproject.toml as the project definition file (modern Python standard).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Use `app/` package structure -- `app/main.py` as ASGI entry point, sub-packages: `app/routers/`, `app/services/`, `app/auth/`, `app/models/`, `app/utils/`, `app/core/`
- **D-02:** Config logic in `app/core/config.py` using Pydantic BaseSettings -- single source of truth
- **D-03:** `tests/` directory at project root, mirroring `app/` structure (e.g., `tests/test_health.py`, `tests/test_config.py`)
- **D-04:** Single unified `Settings` class (Pydantic BaseSettings) -- not split into per-integration classes
- **D-05:** Create `.env.example` with all variable names, placeholder values, and comments explaining each
- **D-06:** Strict validation -- app crashes on startup if any required env var is missing (fail-fast)
- **D-07:** Define all known config values upfront: API_KEY, KINGDEE_HOST, KINGDEE_APP_ID, KINGDEE_APP_SECRET, DINGTALK_APP_KEY, DINGTALK_APP_SECRET, DINGTALK_HOST, YIDA_HOST, LOG_LEVEL, SERVER_PORT
- **D-08:** JSON structured log output -- every log line is valid JSON
- **D-09:** Standard fields per log entry: timestamp, level, method, path, status_code, duration_ms
- **D-10:** ASGI logging middleware -- auto-intercepts all requests, logs method/path/status/duration with zero manual effort per route
- **D-11:** Standard log levels: INFO for requests/responses, WARNING for auth failures, ERROR for exceptions, DEBUG for detailed debugging
- **D-12:** `GET /health` returns `{"status": "ok"}` -- simple ping, no version/uptime info
- **D-13:** All API routes use `/api/` prefix (consistent with Phase 3 endpoint `/api/purchase-order/sync`)
- **D-14:** Skip CORS middleware -- YiDa connectors call server-to-server, not from browsers

### Claude's Discretion
- Exact .env.example formatting and comment style
- Logging library choice (structlog vs stdlib json formatter)
- Middleware implementation details
- requirements.txt / pyproject.toml formatting

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SETUP-01 | FastAPI project skeleton with modular directory structure (routers/services/auth/models/utils) | Standard Stack (FastAPI 0.136+), Architecture Patterns (app/ package layout) |
| SETUP-02 | Configuration management module supporting .env environment variable loading (API Key, AppKey/Secret, Host URLs) | Standard Stack (pydantic-settings 2.14+), Code Examples (BaseSettings with env_file), Don't Hand-Roll (env parsing) |
| SETUP-03 | Logging module recording request/response/duration/exception information | Standard Stack (structlog 25.5+), Code Examples (ASGI middleware + JSONRenderer), Architecture Patterns (logging setup) |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastapi | 0.136.0 | Web framework | Async-first, auto OpenAPI, Pydantic integration, de facto standard for Python APIs [VERIFIED: pip registry] |
| uvicorn | 0.44.0 | ASGI server | Production-grade ASGI server, recommended by FastAPI docs [VERIFIED: pip registry] |
| pydantic | 2.12.4 | Data validation | Bundled with FastAPI, type-safe validation and serialization [VERIFIED: pip registry, installed] |
| pydantic-settings | 2.14.0 | Environment config | BaseSettings with .env support, separate package since Pydantic v2 [VERIFIED: pip registry] |
| httpx | 0.28.1 | Async HTTP client | Async support, HTTP/2, connection pooling -- needed for calling YiDa/Kingdee APIs in later phases [VERIFIED: pip registry] |
| structlog | 25.5.0 | Structured logging | Built-in JSON renderer, stdlib integration, processor pipeline for flexible formatting [VERIFIED: pip registry] |
| python-dotenv | 1.2.2 | .env file loading | Required by pydantic-settings for .env support [VERIFIED: pip registry] |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 8.x | Test framework | All unit tests in tests/ directory |
| pytest-asyncio | 0.26+ | Async test support | Testing async FastAPI endpoints |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| structlog | stdlib logging + python-json-logger | structlog provides richer processor pipeline and better developer experience; stdlib approach is simpler but requires manual JSON formatting configuration |
| pyproject.toml | requirements.txt | pyproject.toml is the modern PEP 621 standard; requirements.txt is simpler but lacks metadata. Recommend pyproject.toml for project definition, optionally generate requirements.txt for deployment |

**Installation:**
```bash
pip install fastapi==0.136.0 uvicorn==0.44.0 pydantic==2.12.4 pydantic-settings==2.14.0 httpx==0.28.1 structlog==25.5.0 python-dotenv==1.2.2
```

**Version verification (2026-04-21):**
| Package | Latest | Installed Locally | Action |
|---------|--------|-------------------|--------|
| fastapi | 0.136.0 | 0.109.0 | Upgrade needed |
| uvicorn | 0.44.0 | not installed | Install needed |
| pydantic | 2.12.4 | 2.12.4 | Current |
| pydantic-settings | 2.14.0 | 2.12.0 | Upgrade recommended |
| httpx | 0.28.1 | 0.26.0 | Upgrade recommended |
| structlog | 25.5.0 | not installed | Install needed |
| python-dotenv | 1.2.2 | 1.1.0 | Upgrade recommended |

## Project Constraints (from CLAUDE.md)

- **Tech Stack locked:** Python 3.10+ / FastAPI / httpx / Pydantic
- **Auth scheme:** YiDa->middleware uses API Key, middleware->YiDa uses DingTalk access_token, middleware->Kingdee uses Kingdee access_token
- **Kingdee API path:** `pm/pm_purorderbill/add`, AppID is `NEIBU`
- **Token expiry:** Kingdee access_token valid for 2 hours (7200s)
- **Deployment target:** Cloud server + Systemd/Nginx, HTTPS
- **Do NOT use:** Flask, requests, Django, Celery, Docker

## Architecture Patterns

### Recommended Project Structure
```
D:\projects\宜搭-金蝶中间件\
├── app/                        # Main application package
│   ├── __init__.py             # Empty or version marker
│   ├── main.py                 # ASGI entry point, FastAPI app creation
│   ├── core/                   # Cross-cutting concerns
│   │   ├── __init__.py
│   │   ├── config.py           # Settings class (Pydantic BaseSettings)
│   │   └── logging.py          # Structlog configuration + middleware
│   ├── routers/                # API route handlers
│   │   ├── __init__.py
│   │   └── health.py           # GET /health endpoint
│   ├── services/               # Business logic (Phase 3 populates)
│   │   └── __init__.py
│   ├── auth/                   # Authentication modules (Phase 2 populates)
│   │   └── __init__.py
│   ├── models/                 # Pydantic schemas (Phase 2/3 populates)
│   │   └── __init__.py
│   └── utils/                  # Shared utilities
│       └── __init__.py
├── tests/                      # Test directory (mirrors app/)
│   ├── __init__.py
│   ├── test_health.py          # Health endpoint tests
│   └── test_config.py          # Configuration loading tests
├── .env.example                # Template for environment variables
├── .env                        # Actual env vars (gitignored)
├── .gitignore                  # Python gitignore
├── pyproject.toml              # Project metadata and dependencies
└── README.md                   # (Only if requested)
```

### Pattern 1: Pydantic BaseSettings for Configuration (D-02, D-04)
**What:** Single `Settings` class that reads environment variables from .env file and validates them at startup.
**When to use:** Application startup -- one instance created and reused across the app.
**Key detail:** In Pydantic v2, `BaseSettings` moved to the separate `pydantic-settings` package. Import from `pydantic_settings` (not `pydantic`). [VERIFIED: structlog docs, pip registry]

```python
# Source: pydantic-settings docs + CONTEXT.md D-07
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Authentication
    API_KEY: str  # YiDa->middleware API key (required, fail-fast if missing)

    # Kingdee
    KINGDEE_HOST: str
    KINGDEE_APP_ID: str
    KINGDEE_APP_SECRET: str

    # DingTalk / YiDa
    DINGTALK_APP_KEY: str
    DINGTALK_APP_SECRET: str
    DINGTALK_HOST: str = "https://oapi.dingtalk.com"
    YIDA_HOST: str = "https://api.dingtalk.com"

    # Server
    LOG_LEVEL: str = "INFO"
    SERVER_PORT: int = 8000

# Singleton access
settings = Settings()  # Fails at import if required vars missing (D-06)
```

### Pattern 2: Structlog JSON Configuration (D-08, D-09)
**What:** Configure structlog to output JSON with standard fields (timestamp, level, method, path, status_code, duration_ms).
**When to use:** Application startup, before creating the FastAPI app.
**Recommended approach:** Use structlog's stdlib integration with `ProcessorFormatter` to unify structlog and standard library log output. [CITED: structlog.org/en/stable/standard-library.html]

```python
# Source: structlog 25.5.0 docs - "Rendering within structlog" pattern
import logging
import structlog

def setup_logging(log_level: str = "INFO"):
    """Configure structlog for JSON output integrated with stdlib logging."""
    shared_processors = [
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    structlog.configure(
        processors=shared_processors + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Configure stdlib to use ProcessorFormatter with JSONRenderer
    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),  # JSON output
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Silence noisy loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
```

### Pattern 3: ASGI Logging Middleware (D-10)
**What:** Starlette BaseHTTPMiddleware that intercepts every request and logs method, path, status_code, duration_ms.
**When to use:** Register as the outermost middleware on the FastAPI app.
**Important:** Use `starlette.middleware.base.BaseHTTPMiddleware` (bundled with FastAPI/Starlette) -- no extra package needed. [ASSUMED: standard Starlette pattern]

```python
# Source: Starlette docs + FastAPI middleware patterns
import time
import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger("app.access")

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        response: Response = await call_next(request)

        duration_ms = round((time.time() - start_time) * 1000, 2)

        logger.info(
            "http_request",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )

        return response
```

### Pattern 4: FastAPI App Factory
**What:** Create the FastAPI application instance with middleware and routers registered.
**When to use:** In `app/main.py`, called by uvicorn entry point.

```python
# app/main.py
from fastapi import FastAPI
from app.core.config import settings
from app.core.logging import setup_logging
from app.routers import health
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.logging import RequestLoggingMiddleware

# Initialize logging before creating app
setup_logging(settings.LOG_LEVEL)

app = FastAPI(
    title="YiDa-Kingdee Middleware",
    docs_url="/docs",
    redoc_url=None,
)

# Register middleware (order matters: outermost first)
app.add_middleware(RequestLoggingMiddleware)

# Register routers
app.include_router(health.router)
```

### Pattern 5: Health Check Router (D-12, D-13)
**What:** Simple GET /health endpoint returning `{"status": "ok"}`.

```python
# app/routers/health.py
from fastapi import APIRouter

router = APIRouter(tags=["health"])

@router.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Note on D-13 (API prefix):** The health endpoint does NOT need the `/api/` prefix since it is an infrastructure endpoint, not a business API. The `/api/` prefix applies to business routes added in Phase 3. This is a judgment call within Claude's discretion area. If the user wants `/api/health` instead, it's a one-line change.

### Anti-Patterns to Avoid
- **Importing BaseSettings from pydantic directly:** In Pydantic v2, `BaseSettings` was moved to `pydantic-settings` package. Importing from `pydantic` will fail. [VERIFIED: pip registry, structlog docs]
- **Using requests library:** Will block the FastAPI async event loop. Use httpx instead. [LOCKED in CLAUDE.md]
- **Hardcoding config values:** All config must come from environment variables via BaseSettings.
- **Splitting Settings into multiple classes:** D-04 locks a single unified Settings class.
- **Adding CORS middleware:** D-14 explicitly skips CORS since YiDa connectors are server-to-server.
- **Putting .env in git:** .env contains secrets and must be gitignored. Only .env.example is committed.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Environment variable parsing | Manual os.getenv() with type coercion | pydantic-settings BaseSettings | Handles type coercion, validation, .env loading, missing-var errors, and defaults in one place |
| JSON log formatting | Manual json.dumps() per log call | structlog JSONRenderer | Handles edge cases (non-serializable objects, exception formatting, Unicode), consistent output format |
| Request timing | Manual start/end timestamp in each route | ASGI middleware with BaseHTTPMiddleware | Zero per-route effort, guaranteed coverage of all endpoints |
| .env file loading | Custom file parser | python-dotenv (via pydantic-settings) | Handles comments, quotes, multiline values, variable expansion |

## Common Pitfalls

### Pitfall 1: Importing BaseSettings from wrong package
**What goes wrong:** `from pydantic import BaseSettings` raises ImportError in Pydantic v2.
**Why it happens:** BaseSettings was extracted to a separate package starting with Pydantic v2. Many tutorials still reference the old import path.
**How to avoid:** Always use `from pydantic_settings import BaseSettings, SettingsConfigDict`.
**Warning signs:** ImportError on startup.

### Pitfall 2: Missing .env file causes silent failure
**What goes wrong:** App starts but all config values are unset or wrong type, causing confusing runtime errors.
**Why it happens:** By default, pydantic-settings does not raise errors for missing .env files -- it just skips loading.
**How to avoid:** D-06 requires fail-fast. Mark all critical fields as required (no default value) in Settings class. Pydantic raises ValidationError at instantiation if any required field is missing from both environment and .env file.
**Warning signs:** Settings loads successfully but values are None or empty strings at runtime.

### Pitfall 3: structlog and stdlib logging produce inconsistent output formats
**What goes wrong:** structlog logs are JSON but uvicorn/httpx logs are plain text, creating mixed log streams that are hard to parse.
**Why it happens:** structlog and stdlib logging have separate output pipelines unless explicitly unified.
**How to avoid:** Use structlog's ProcessorFormatter as the stdlib formatter so ALL log output (including third-party libraries) goes through the same JSON rendering pipeline. [CITED: structlog.org/en/stable/standard-library.html]
**Warning signs:** Mixed JSON and plain-text lines in log output.

### Pitfall 4: BaseHTTPMiddleware does not capture streaming response body
**What goes wrong:** If any endpoint returns a StreamingResponse, the middleware may not correctly capture status_code or may consume the body.
**Why it happens:** BaseHTTPMiddleware reads the response to capture status but streaming responses are consumed in the process.
**How to avoid:** For this project, all responses are small JSON objects (no streaming), so this is not a practical concern. If streaming is added later, switch to pure ASGI middleware.
**Warning signs:** Empty response bodies on streaming endpoints.

### Pitfall 5: pyproject.toml vs requirements.txt confusion
**What goes wrong:** Project has both pyproject.toml and requirements.txt with inconsistent versions.
**Why it happens:** Confusion about which file is the source of truth.
**How to avoid:** Use pyproject.toml as the single source of truth for dependencies. Generate requirements.txt from it only if needed for deployment tooling (`pip install .` reads pyproject.toml directly).
**Warning signs:** `pip install -r requirements.txt` installs different versions than `pip install -e .`.

## Code Examples

### Complete pyproject.toml
```toml
# Source: PEP 621 standard
[project]
name = "yida-kingdee-middleware"
version = "0.1.0"
description = "Middleware service bridging DingTalk YiDa and Kingdee K3 Cloud"
requires-python = ">=3.10"
dependencies = [
    "fastapi>=0.115",
    "uvicorn>=0.34",
    "pydantic>=2.10",
    "pydantic-settings>=2.10",
    "httpx>=0.28",
    "structlog>=25.0",
    "python-dotenv>=1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.26",
    "httpx",  # Also used for TestClient
]
```

### Complete .env.example (D-05, D-07)
```bash
# ============================================
# YiDa-Kingdee Middleware Configuration
# ============================================
# Copy this file to .env and fill in actual values.
# All variables are REQUIRED unless noted otherwise.

# --- Authentication ---
# API Key for YiDa inbound requests (Header: X-API-Key)
API_KEY=your_api_key_here

# --- Kingdee K3 Cloud ---
# Kingdee API host (e.g., https://your-kingdee.example.com)
KINGDEE_HOST=https://kingdee.example.com
# Kingdee application credentials
KINGDEE_APP_ID=NEIBU
KINGDEE_APP_SECRET=your_kingdee_app_secret

# --- DingTalk / YiDa ---
# DingTalk OpenAPI application credentials
DINGTALK_APP_KEY=your_dingtalk_app_key
DINGTALK_APP_SECRET=your_dingtalk_app_secret
# DingTalk API host (default: https://oapi.dingtalk.com)
DINGTALK_HOST=https://oapi.dingtalk.com
# YiDa API host (default: https://api.dingtalk.com)
YIDA_HOST=https://api.dingtalk.com

# --- Server ---
# Log level: DEBUG, INFO, WARNING, ERROR (default: INFO)
LOG_LEVEL=INFO
# Server port (default: 8000)
SERVER_PORT=8000
```

### Running the Application
```bash
# Development
uvicorn app.main:app --reload --port 8000

# Or via Python
python -m uvicorn app.main:app --reload --port 8000
```

### Testing the Health Endpoint
```bash
# Using httpx CLI or curl
curl http://localhost:8000/health
# Expected: {"status": "ok"}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `pydantic.BaseSettings` | `pydantic_settings.BaseSettings` | Pydantic v2 (2023) | Must install separate `pydantic-settings` package |
| requirements.txt as primary | pyproject.toml (PEP 621) | Python 3.10+ | Modern project metadata standard, single file for all config |
| `python-json-logger` + stdlib | structlog with JSONRenderer | structlog 22.x+ | Richer processor pipeline, better developer ergonomics |
| Manual request logging per route | ASGI middleware auto-logging | FastAPI/Starlette native | Zero-effort coverage of all routes |

**Deprecated/outdated:**
- `from pydantic import BaseSettings`: Removed in Pydantic v2. Use `from pydantic_settings import BaseSettings`.
- structlog `PrintLoggerFactory()` for production: Use `stdlib.LoggerFactory()` for proper integration.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Health endpoint does NOT need `/api/` prefix (it is infrastructure, not business API) | Architecture Patterns / Pattern 5 | Low -- one-line change to add prefix |
| A2 | BaseHTTPMiddleware is sufficient for request logging (no streaming responses in this project) | Common Pitfalls / Pitfall 4 | Low -- all responses are small JSON |
| A3 | pyproject.toml is preferred over requirements.txt for this project | Don't Hand-Roll, Code Examples | Low -- either works, pyproject.toml is modern standard |
| A4 | structlog is the right choice over stdlib json formatter (Claude's discretion area) | Standard Stack | Low -- CONTEXT.md lists both as options |

## Open Questions

1. **Virtual environment approach**
   - What we know: Python 3.13.9 is installed via Anaconda. Project needs isolated dependencies.
   - What's unclear: Whether to use venv, conda env, or pip within the Anaconda environment.
   - Recommendation: Use `python -m venv .venv` for a standard virtual environment. Anaconda's pip can create conflicts.

2. **Health endpoint path prefix**
   - What we know: D-12 says GET /health, D-13 says all API routes use /api/ prefix.
   - What's unclear: Whether health check counts as an "API route" or an infrastructure route.
   - Recommendation: Use `/health` without prefix (infrastructure endpoint). Business routes in Phase 3 get `/api/` prefix.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.10+ | Runtime | Available | 3.13.9 | -- |
| pip | Package management | Available | 25.3 | -- |
| fastapi | Web framework | Available (outdated) | 0.109.0 | Upgrade to 0.136.0 |
| uvicorn | ASGI server | Not installed | -- | Install 0.44.0 |
| pydantic | Data validation | Available | 2.12.4 | -- |
| pydantic-settings | Configuration | Available (outdated) | 2.12.0 | Upgrade to 2.14.0 |
| httpx | HTTP client | Available (outdated) | 0.26.0 | Upgrade to 0.28.1 |
| structlog | Logging | Not installed | -- | Install 25.5.0 |
| python-dotenv | .env loading | Available (outdated) | 1.1.0 | Upgrade to 1.2.2 |
| pytest | Testing | Not checked | -- | Install if missing |
| pytest-asyncio | Async testing | Not checked | -- | Install if missing |

**Missing dependencies with no fallback:**
- uvicorn -- must install (ASGI server is required to run FastAPI)
- structlog -- must install (required for JSON logging per D-08)

**Missing dependencies with fallback:**
- None -- all missing packages are hard requirements.

## Sources

### Primary (HIGH confidence)
- pip registry (pip index versions) -- verified all package versions on 2026-04-21
- structlog 25.5.0 official docs (structlog.org) -- JSONRenderer, stdlib integration, ProcessorFormatter patterns
- pydantic-settings GitHub/PyPI -- BaseSettings API in v2

### Secondary (MEDIUM confidence)
- FastAPI middleware patterns from community (Starlette BaseHTTPMiddleware for request logging)
- PyPI version history for httpx (0.28.1 latest, no 2026 releases yet)

### Tertiary (LOW confidence)
- None -- all findings verified through primary or secondary sources.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all versions verified via pip registry, APIs confirmed via official docs
- Architecture: HIGH -- directory layout locked by D-01, patterns follow FastAPI best practices
- Pitfalls: HIGH -- Pydantic v2 BaseSettings migration is well-documented, structlog integration verified from official docs

**Research date:** 2026-04-21
**Valid until:** 2026-05-21 (Python web stack evolves slowly, 30 days is conservative)
