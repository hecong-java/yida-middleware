# Phase 5: Demo - Research

**Researched:** 2026-04-24
**Domain:** Admin management system (React + FastAPI + SQLite + JWT + DingTalk Webhook)
**Confidence:** HIGH

## Summary

Phase 5 transforms the existing hardcoded YiDa-Kingdee middleware into a full admin-managed system. The core change is replacing hardcoded field mappings in `transform.py` with database-driven configuration loaded per "scheme". A React admin panel (Ant Design + Vite) provides CRUD for schemes, field mappings, log viewing, and alert configuration. The backend adds SQLAlchemy 2.0 async models, JWT admin auth, idempotency key support, and DingTalk webhook alerting.

The existing codebase is well-structured and already uses the patterns (FastAPI routers, httpx async, structlog, Pydantic models) that Phase 5 builds upon. The main refactoring targets are `transform.py` (make mapping dicts loadable from DB), `api.py` (add schemeId parameter), `config.py` (add DB/JWT/webhook settings), and `schemas.py` (extend request model). A new `app/admin/` module handles admin API routes, and a `app/db/` module handles database setup, models, and migrations.

**Primary recommendation:** Use SQLAlchemy 2.0 async + aiosqlite for the database layer, PyJWT (not python-jose) for JWT tokens, Ant Design 6.x with Vite for the frontend, and serve the React build via FastAPI StaticFiles with a catch-all route for SPA navigation. Implement idempotency via a simple database table keyed by hash of schemeId + formInstanceIdList.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Frontend uses React + Ant Design Pro
- **D-02:** Database uses SQLite
- **D-03:** ORM uses SQLAlchemy 2.0 (async mode) + Alembic for migrations
- **D-04:** Core features: scheme management (WEB-01), field mapping config (WEB-02), log viewing (WEB-03), exception display & alerts (WEB-04)
- **D-05:** Advanced: only idempotency support (ADV-04) via Idempotency-Key
- **D-06:** Deferred: multi-instance grouping (ADV-01), validation rule engine (ADV-02), batch query pagination (ADV-03)
- **D-07:** Admin backend uses JWT Token auth
- **D-08:** Simple admin role -- all functions after login, no multi-role. Future RBAC extensible
- **D-09:** First startup auto-creates default admin account (admin/admin), force password change on first login
- **D-10:** Field mappings stored in DB, managed via admin CRUD
- **D-11:** Table-form config UI -- left column YiDa component ID, right column Kingdee field name
- **D-12:** Mapping changes take effect immediately -- no restart, load from DB on each request
- **D-13:** React build served by FastAPI StaticFiles -- single port, no CORS issues
- **D-14:** Centralized scheme model -- one scheme = basic info + YiDa config + Kingdee config + field mappings (header + entry + subform component ID)
- **D-15:** YiDa connector request body includes schemeId, middleware loads config from DB by schemeId
- **D-16:** Sync logs stored in DB -- request params, Kingdee response, duration, status, error, linked scheme
- **D-17:** Logs kept permanently -- no auto-cleanup
- **D-18:** Alerts via DingTalk custom robot Webhook -- only needs Webhook URL + Secret
- **D-19:** Aggregated alert strategy -- same scheme failures aggregated by time window to avoid alert storms

### Claude's Discretion
- React project directory structure (app/frontend/ or standalone)
- Ant Design Pro version and specific component selection
- SQLAlchemy model definition details (table structure, indexes, relationships)
- Alembic migration script organization
- JWT token validity period and refresh strategy
- Database connection pool configuration
- Log table field granularity (whether to store request body and response body separately)
- Alert aggregation window size (e.g., 5 minutes)
- DingTalk robot message format and template
- Frontend route structure and page layout
- StaticFiles mount path (e.g., /admin/)
- Idempotency key generation strategy and expiry cleanup

### Deferred Ideas (OUT OF SCOPE)
- Multi-instance grouping (ADV-01) -- requires async task queue, major architecture change
- Validation rule engine (ADV-02) -- current basic required field validation is sufficient
- Batch query pagination (ADV-03) -- current data volume does not trigger limits
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| WEB-01 | Web management interface for scheme CRUD management | SQLAlchemy Scheme model, FastAPI admin router, React ProTable CRUD pages |
| WEB-02 | Visual field mapping configuration, no hardcoding | Scheme header_mapping + entry_mapping JSON columns, React dynamic form table |
| WEB-03 | Log viewing and search | SyncLog SQLAlchemy model with indexes on scheme_id/status/created_at, React ProTable with filters |
| WEB-04 | Exception display and alert notifications | SyncLog error fields, DingTalk webhook markdown message, aggregation by time window |
| ADV-04 | Idempotency support (Idempotency-Key) | IdempotencyRecord DB table, hash-based key from schemeId+instanceIds, 24h TTL cleanup |
</phase_requirements>

## Standard Stack

### Core (Backend)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| SQLAlchemy | 2.0.49 (installed) | Async ORM for SQLite | [VERIFIED: pip show] Only production-grade Python ORM with full async support. Works with SQLite via aiosqlite driver |
| Alembic | 1.18.4 (installed) | Database migration management | [VERIFIED: pip show] Official SQLAlchemy migration tool. Generates migration scripts from model diffs |
| aiosqlite | 0.22.1 (installed) | Async SQLite driver for SQLAlchemy | [VERIFIED: pip show] Required bridge for SQLAlchemy async engine with SQLite. Connection string: `sqlite+aiosqlite:///./data/middleware.db` |
| PyJWT | 2.10.1 (installed) | JWT token encode/decode | [VERIFIED: pip show] Actively maintained. python-jose is barely maintained and being phased out of FastAPI docs [CITED: github.com/fastapi/fastapi/discussions/11345] |
| bcrypt | 4.0.1 (installed) | Password hashing | [VERIFIED: pip show] Industry standard. Used with passlib for admin password hashing |
| FastAPI | 0.136.0 (installed) | Web framework | [VERIFIED: pip show] Already in use. StaticFiles built-in for serving React build |
| httpx | 0.28.1 (installed) | Async HTTP client | [VERIFIED: pip show] Already in use. Will also be used for DingTalk webhook calls |

### Core (Frontend)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| React | 19.2.5 (latest) | UI framework | [VERIFIED: npm view] Latest stable. Decision D-01 |
| antd | 6.3.6 (latest) | UI component library | [VERIFIED: npm view] Enterprise-grade, rich table/form/modal components. Decision D-01 |
| @ant-design/pro-components | 2.8.10 (latest) | ProTable, ProForm, ProLayout | [VERIFIED: npm view] Pre-built admin components: CRUD tables, search forms, layout scaffolding |
| Vite | 8.0.10 (latest) | Build tool and dev server | [VERIFIED: npm view] Fastest React build tool. Official Ant Design Vite guide [CITED: ant.design/docs/react/use-with-vite] |
| TypeScript | 6.0.3 (latest) | Type safety | [VERIFIED: npm view] Standard for React projects |
| @ant-design/pro-layout | 7.22.7 (latest) | Admin layout with sidebar, header, breadcrumbs | [VERIFIED: npm view] Standard admin layout |

### Supporting (Backend)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| passlib[bcrypt] | 1.7.4 (latest) | Password hashing wrapper | Admin password hashing with bcrypt backend. Wraps bcrypt for easy scheme switching |
| python-multipart | latest | Form data parsing for FastAPI | Required by FastAPI for login form (OAuth2PasswordRequestForm) |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PyJWT | python-jose | python-jose is barely maintained, security concerns. PyJWT is actively maintained [CITED: github.com/fastapi/fastapi/discussions/11345] |
| Ant Design Pro (full scaffold) | antd + pro-components | Full scaffold is opinionated and heavy. Using antd + @ant-design/pro-components individually gives more control |
| SQLite | PostgreSQL/MySQL | SQLite is zero-config, perfect for single-server demo. Upgrade path: change connection string only [ASSUMED] |

**Installation (backend):**
```bash
pip install sqlalchemy alembic aiosqlite pyjwt "passlib[bcrypt]" python-multipart
```

**Installation (frontend, in app/frontend/):**
```bash
npm create vite@latest app/frontend -- --template react-ts
cd app/frontend
npm install antd @ant-design/pro-components @ant-design/pro-layout
npm install axios react-router-dom
```

**Version verification:**
```
SQLAlchemy: 2.0.49 (installed)
Alembic: 1.18.4 (installed)
aiosqlite: 0.22.1 (installed)
PyJWT: 2.10.1 (installed)
bcrypt: 4.0.1 (installed)
FastAPI: 0.136.0 (installed)
antd: 6.3.6 (npm registry)
React: 19.2.5 (npm registry)
Vite: 8.0.10 (npm registry)
```

## Architecture Patterns

### Recommended Project Structure
```
app/
├── admin/                    # NEW: Admin API routes
│   ├── __init__.py
│   ├── auth.py               # JWT login, token verification dependency
│   ├── router.py             # Admin API router (/admin/api/)
│   ├── schemes.py            # Scheme CRUD endpoints
│   ├── sync_logs.py          # Sync log query endpoints
│   ├── dashboard.py          # Dashboard stats endpoint
│   └── alerts.py             # Alert configuration and test endpoints
├── db/                       # NEW: Database layer
│   ├── __init__.py
│   ├── engine.py             # Async engine, session factory, get_db dependency
│   ├── base.py               # SQLAlchemy declarative base
│   ├── models.py             # All SQLAlchemy models (Scheme, FieldMapping, SyncLog, AdminUser, IdempotencyRecord)
│   └── seed.py               # First-run: create tables, seed default admin
├── services/
│   ├── alert_service.py      # NEW: DingTalk webhook alert logic
│   ├── idempotency.py        # NEW: Idempotency key check/record
│   ├── transform.py          # MODIFIED: accepts mapping dicts as params instead of module-level constants
│   ├── kingdee_service.py    # MINOR: API path from scheme config
│   └── yida_service.py       # MINOR: YiDa params from scheme config
├── models/
│   └── schemas.py            # MODIFIED: add schemeId to SyncPurchaseOrderRequest
├── core/
│   └── config.py             # MODIFIED: add DATABASE_URL, JWT_SECRET, DINGTALK_WEBHOOK_URL, etc.
├── routers/
│   └── api.py                # MODIFIED: load scheme from DB, pass to transform
├── main.py                   # MODIFIED: startup init DB, mount admin routes, mount StaticFiles
└── frontend/                 # NEW: React admin SPA
    ├── src/
    │   ├── pages/
    │   │   ├── Login/         # Login page with force-change-password
    │   │   ├── Dashboard/     # Overview stats
    │   │   ├── Schemes/       # Scheme CRUD + field mapping editor
    │   │   └── Logs/          # Sync log table with filters
    │   ├── components/        # Shared components
    │   ├── services/          # API client (axios)
    │   ├── App.tsx
    │   └── main.tsx
    ├── package.json
    └── vite.config.ts
alembic/                      # NEW: Alembic migration directory
├── versions/                 # Migration scripts
└── env.py                    # Async migration runner
alembic.ini                   # NEW: Alembic config
data/                         # NEW: SQLite database file directory
└── middleware.db
```

### Pattern 1: Async SQLAlchemy Session Dependency
**What:** Per-request database session via FastAPI Depends
**When to use:** Every admin API endpoint and sync endpoint that reads scheme config
**Example:**
```python
# Source: [ASSUMED] based on SQLAlchemy 2.0 async docs + FastAPI patterns
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

async_engine = create_async_engine(
    "sqlite+aiosqlite:///./data/middleware.db",
    echo=False,
    connect_args={"check_same_thread": False},  # SQLite-specific
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

### Pattern 2: FastAPI StaticFiles + SPA Catch-All
**What:** Serve React build from FastAPI with client-side routing support
**When to use:** Mounting the admin frontend
**Example:**
```python
# Source: [CITED: medium.com/@c.tasca.1971, stackoverflow.com/questions/79531467]
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

# Mount API routes FIRST (order matters)
app.include_router(admin_router)

# Mount static assets (JS, CSS, images)
app.mount("/admin/assets", StaticFiles(directory="app/frontend/dist/assets"), name="admin-assets")

# Catch-all route for SPA -- must be LAST
@app.get("/admin/{path:path}")
async def admin_spa(path: str):
    """Serve React SPA for all /admin/* routes."""
    file_path = Path("app/frontend/dist") / path
    if file_path.is_file():
        return FileResponse(file_path)
    return FileResponse("app/frontend/dist/index.html")
```

### Pattern 3: JWT Admin Authentication
**What:** Login endpoint returns JWT, subsequent requests include Bearer token
**When to use:** All /admin/api/ routes except /admin/api/login
**Example:**
```python
# Source: [ASSUMED] standard FastAPI JWT pattern
import jwt
from datetime import datetime, timedelta, timezone

SECRET_KEY = settings.JWT_SECRET
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480  # 8 hours

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def verify_admin_token(token: str = Depends(oauth2_scheme)) -> dict:
    """FastAPI dependency for admin route protection."""
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    username = payload.get("sub")
    if username is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    return payload
```

### Pattern 4: Dynamic Field Mapping from DB
**What:** Load scheme configuration from database instead of hardcoded dicts
**When to use:** Every sync request that needs field mappings
**Example:**
```python
# Source: [ASSUMED] based on existing transform.py pattern
async def load_scheme(db: AsyncSession, scheme_id: str) -> Scheme:
    """Load scheme with field mappings from database."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise ValueError(f"Scheme '{scheme_id}' not found")
    return scheme

# Modified transform.py signature:
def build_kingdee_payload(
    instances: list[dict],
    header_mapping: dict[str, str],     # was YIDA_TO_KINGDEE_HEADER_MAP
    entry_mapping: dict[str, str],      # was YIDA_TO_KINGDEE_ENTRY_MAP
    constant_fields: dict,              # was _CONSTANT_FIELDS
    entry_constant_fields: dict,        # was _ENTRY_CONSTANT_FIELDS
    subform_component_id: str,          # was SUBFORM_COMPONENT_ID
    entry_id_yida_field: str,           # was ENTRY_ID_YIDA_FIELD
    org_number: str,                    # was hardcoded "hnnl8888"
) -> dict:
    # ... same logic but uses passed-in parameters
```

### Pattern 5: DingTalk Webhook Alert
**What:** Send markdown-formatted alerts to DingTalk group via custom robot
**When to use:** When sync fails and aggregation window triggers
**Example:**
```python
# Source: [CITED: open.dingtalk.com/document/dingstart/custom-bot-send-message-type]
import hashlib, hmac, base64, time, urllib.parse

def sign_dingtalk_webhook(secret: str, webhook_url: str) -> str:
    timestamp = str(round(time.time() * 1000))
    string_to_sign = f"{timestamp}\n{secret}"
    hmac_code = hmac.new(
        secret.encode("utf-8"),
        string_to_sign.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
    return f"{webhook_url}&timestamp={timestamp}&sign={sign}"

# Markdown message format:
alert_body = {
    "msgtype": "markdown",
    "markdown": {
        "title": "Sync Failure Alert",
        "text": "### Sync Failure Alert\n..."
    }
}
```

### Anti-Patterns to Avoid
- **Reading DB on every transform field iteration:** Load scheme config ONCE per sync request, pass to transform. Do not query DB inside loops
- **Blocking sync endpoint for alerting:** Fire-and-forget alert via asyncio.create_task. Do not await alert sending in the sync hot path
- **Storing raw passwords:** Always hash with bcrypt. Never store plaintext
- **SQLite without WAL mode:** Must enable WAL journal mode for concurrent read/write support. Set via `PRAGMA journal_mode=WAL` in connect_args or engine events
- **Mounting StaticFiles before API routes:** API routes MUST be registered before the catch-all SPA route, or they get swallowed

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JWT encode/decode | Custom HMAC token logic | PyJWT | Handles expiration, claims, algorithm selection. Edge cases in spec compliance |
| Password hashing | Custom salt+hash | passlib[bcrypt] | bcrypt handles salting, cost factor, timing attacks automatically |
| Database migrations | Manual SQL scripts | Alembic | Handles schema diffs, rollback, upgrade/downgrade. SQLite has limited ALTER TABLE support |
| Admin UI layout | Custom CSS grid layout | @ant-design/pro-layout | Sidebar, header, breadcrumbs, responsive collapse all pre-built |
| CRUD table pages | Custom table with pagination | @ant-design/pro-table | Built-in search, pagination, filters, CRUD toolbar |
| Form validation | Custom validation logic | Pydantic (backend) + antd Form rules (frontend) | Declarative, type-safe, automatic error display |
| API client | Raw fetch calls | axios | Interceptors for JWT token injection, error handling, request/response transforms |

**Key insight:** The admin system is mostly CRUD + configuration. Pro-components and Pydantic eliminate most custom code. Focus effort on the scheme-to-transform integration and idempotency logic.

## Common Pitfalls

### Pitfall 1: SQLite Write Locking Under Async
**What goes wrong:** Multiple async requests try to write simultaneously, getting "database is locked" errors
**Why it happens:** SQLite uses file-level write locks. Even with aiosqlite, concurrent writes serialize
**How to avoid:** (1) Enable WAL mode: `connect_args={"check_same_thread": False}` + `PRAGMA journal_mode=WAL` via engine event. (2) Set reasonable pool size. (3) Write-heavy operations (sync logs) should be quick
**Warning signs:** Intermittent 500 errors on sync endpoints, "database is locked" in logs
[VERIFIED: stackoverflow.com/questions/79707043, reddit.com/r/FastAPI/comments/1ra1xlg]

### Pitfall 2: StaticFiles Catch-All Swallows API Routes
**What goes wrong:** Admin API endpoints return the React SPA HTML instead of JSON
**Why it happens:** FastAPI route matching is order-dependent. If the catch-all `/{path:path}` or `StaticFiles` mount is registered before API routes, it intercepts everything
**How to avoid:** Register `/admin/api/*` router BEFORE mounting StaticFiles. The catch-all SPA route must be the absolute last route registered
**Warning signs:** API calls return HTML instead of JSON, 200 status on non-existent API paths
[CITED: medium.com/@c.tasca.1971]

### Pitfall 3: Alembic Async env.py Misconfiguration
**What goes wrong:** `alembic upgrade head` fails with "cannot await in non-async context"
**Why it happens:** Default Alembic env.py uses synchronous engine. Must replace with async engine and `asyncio.run()` wrapper
**How to avoid:** Use `run_async_migrations()` pattern with `connectable = create_async_engine(...)` and `await connection.run_sync(do_run_migrations)` in env.py
**Warning signs:** Alembic commands fail with asyncio-related errors
[CITED: dev.to/amverum/asynchronous-sqlalchemy-2]

### Pitfall 4: DingTalk Webhook Rate Limiting
**What goes wrong:** Alerts stop being delivered after burst of failures
**Why it happens:** DingTalk limits custom robots to 20 messages per minute per robot. Exceeding triggers 10-minute block
**How to avoid:** Implement aggregation window (D-19): collect failures per scheme within time window (recommend 5 minutes), send one summary alert. Never send per-failure alerts
**Warning signs:** Alerts stop arriving after many failures in short time
[VERIFIED: open.dingtalk.com/document/dingstart/custom-bot-to-send-group-chat-messages]

### Pitfall 5: Frontend Build Not Included in Deployment
**What goes wrong:** After deployment, /admin/ returns 404
**Why it happens:** React must be built (`npm run build`) and the `dist/` output must exist when FastAPI starts
**How to avoid:** Add build step to deployment process. Consider adding a startup check that warns if `dist/index.html` is missing. Document build step in deployment instructions
**Warning signs:** 404 on /admin/, StaticFiles raises FileNotFoundError

### Pitfall 6: Python-Jose Security Issues
**What goes wrong:** Using python-jose for JWT introduces unmaintained dependency with known issues
**Why it happens:** python-jose has had no meaningful updates, FastAPI community is moving away from it
**How to avoid:** Use PyJWT directly. Same API surface for HS256 JWT tokens. Already installed (v2.10.1)
**Warning signs:** CVE reports against python-jose
[CITED: github.com/fastapi/fastapi/discussions/11345]

## Code Examples

### SQLAlchemy Models (Core Tables)
```python
# Source: [ASSUMED] based on SQLAlchemy 2.0 docs + CONTEXT.md D-14
from sqlalchemy import Column, String, Text, Integer, Float, DateTime, Boolean, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid

from app.db.base import Base

class Scheme(Base):
    __tablename__ = "schemes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False, comment="Scheme display name")
    description = Column(Text, default="")
    is_active = Column(Boolean, default=True)

    # YiDa configuration
    yida_app_type = Column(String(100), nullable=False)
    yida_form_uuid = Column(String(200), nullable=False)
    yida_system_token = Column(String(200), nullable=False)
    yida_user_id = Column(String(100), nullable=False)

    # Kingdee configuration
    kingdee_api_path = Column(String(200), default="pm/pm_purorderbill/add")
    org_number = Column(String(50), nullable=False)

    # Field mappings stored as JSON
    header_mapping = Column(JSON, nullable=False, comment="kingdee_field -> yida_component_id")
    entry_mapping = Column(JSON, nullable=False, comment="kingdee_field -> yida_component_id")
    constant_fields = Column(JSON, default=dict, comment="Kingdee header constant fields")
    entry_constant_fields = Column(JSON, default=dict, comment="Kingdee entry constant fields")
    entry_org_fields = Column(JSON, default=list, comment="Entry fields that copy from org_number")

    # Subform config
    subform_component_id = Column(String(100), nullable=False)
    entry_id_yida_field = Column(String(100), default="")

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

class SyncLog(Base):
    __tablename__ = "sync_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scheme_id = Column(String(36), ForeignKey("schemes.id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True, comment="success / failed / error")
    form_instance_ids = Column(Text, comment="Comma-separated instance IDs")
    request_params = Column(JSON, comment="Full request body (minus sensitive data)")
    kingdee_response = Column(JSON, comment="Kingdee API response")
    error_message = Column(Text, default="")
    duration_ms = Column(Integer, comment="Processing time in milliseconds")
    idempotency_key = Column(String(64), index=True, comment="Hash of scheme+instances")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

class AdminUser(Base):
    __tablename__ = "admin_users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    must_change_password = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"

    id = Column(String(64), primary_key=True, comment="SHA256 hash of schemeId + formInstanceIds")
    scheme_id = Column(String(36), nullable=False, index=True)
    response_data = Column(JSON, comment="Stored response for replay")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime, nullable=False, index=True, comment="Auto-cleanup threshold")
```

### SQLite WAL Mode Configuration
```python
# Source: [VERIFIED: stackoverflow.com/questions/79707043]
from sqlalchemy import event

async_engine = create_async_engine(
    "sqlite+aiosqlite:///./data/middleware.db",
    connect_args={"check_same_thread": False},
)

@event.listens_for(async_engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")  # Wait up to 5s for locks
    cursor.close()
```

### Alembic Async env.py
```python
# Source: [CITED: dev.to/amverum/asynchronous-sqlalchemy-2]
import asyncio
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata  # Import from app.db.base

def run_migrations_offline() -> None:
    # Standard offline migration
    context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()

def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

### DingTalk Webhook Alert with HMAC Signing
```python
# Source: [VERIFIED: open.dingtalk.com/document/dingstart/custom-bot-to-send-group-chat-messages]
import hmac as hmac_mod
import hashlib
import base64
import time
import urllib.parse
import httpx

async def send_dingtalk_alert(
    webhook_url: str,
    secret: str,
    title: str,
    markdown_text: str,
) -> bool:
    """Send markdown alert via DingTalk custom robot webhook with HMAC signing."""
    timestamp = str(round(time.time() * 1000))
    string_to_sign = f"{timestamp}\n{secret}"
    hmac_code = hmac_mod.new(
        secret.encode("utf-8"),
        string_to_sign.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))

    url = f"{webhook_url}&timestamp={timestamp}&sign={sign}"
    payload = {
        "msgtype": "markdown",
        "markdown": {
            "title": title,
            "text": markdown_text,
        },
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(url, json=payload)
        return response.status_code == 200
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| python-jose for JWT | PyJWT | 2024-2025 | python-jose is barely maintained. PyJWT is actively maintained and recommended |
| Ant Design 5.x | Ant Design 6.x | 2025 | Major version bump, new component token system, breaking changes in theme API |
| Vite 5.x | Vite 8.x | 2025-2026 | Faster builds, improved ESM handling |
| SQLAlchemy 1.4 sync | SQLAlchemy 2.0 async | 2023 | Async-first API, new select() syntax, type-safe queries |
| @ant-design/pro-components standalone | @ant-design/pro-components 2.x | 2024-2025 | Unified package for ProTable, ProForm, ProLayout |

**Deprecated/outdated:**
- python-jose: Barely maintained, security concerns. Use PyJWT instead [CITED: github.com/fastapi/fastapi/discussions/11345]
- Ant Design 5.x: Replaced by 6.x with migration guide. Using 6.x directly is recommended for new projects

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | SQLite WAL mode + busy_timeout is sufficient for the demo's concurrency level | Architecture Patterns | If write contention is higher than expected, may need connection pooling or write serialization |
| A2 | Ant Design Pro components 2.x are compatible with antd 6.x | Standard Stack | If incompatibility exists, may need to pin antd to 5.x or find alternative components |
| A3 | Vite build output in dist/ can be served by FastAPI StaticFiles without additional configuration | Architecture Patterns | May need to adjust vite.config.ts base path to match mount path |
| A4 | React 19 is compatible with @ant-design/pro-components 2.x | Standard Stack | If not, may need to pin React to 18.x |
| A5 | First-run DB initialization (create tables + seed admin) can happen in FastAPI startup event | Architecture Patterns | If startup event timing causes issues, may need a separate CLI command |
| A6 | Alembic async migration with SQLite works reliably | Architecture Patterns | Some SQLite DDL operations may have limitations in Alembic |
| A7 | passlib 1.7.4 is compatible with bcrypt 4.0.1 | Standard Stack | May need to use bcrypt directly if passlib integration has issues |

## Open Questions

1. **Antd 6 + Pro Components 2 compatibility**
   - What we know: Antd 6.3.6 is latest, Pro Components 2.8.10 is latest
   - What's unclear: Whether Pro Components 2.x explicitly supports antd 6.x (major version gap)
   - Recommendation: Test during Wave 0. If incompatible, pin antd to latest 5.x series which is known to work

2. **React 19 + Pro Components compatibility**
   - What we know: React 19 is latest stable
   - What's unclear: Whether Pro Components 2.x has React 19 peer dependency support
   - Recommendation: Use React 18.x if React 19 causes peer dependency warnings

3. **Alert aggregation window size**
   - What we know: D-19 says aggregate by time window, Claude decides size
   - What's unclear: Optimal window for this use case
   - Recommendation: Use 5 minutes. Aligns with DingTalk's 20msg/min limit. Collect failures, send one summary every 5 minutes

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.10+ | Backend runtime | Yes | 3.13.9 | -- |
| Node.js 16+ | Frontend build | Yes | 24.13.1 | -- |
| npm 8+ | Frontend package management | Yes | 11.8.0 | -- |
| SQLAlchemy | Database ORM | Yes | 2.0.49 | -- |
| Alembic | DB migrations | Yes | 1.18.4 | -- |
| aiosqlite | Async SQLite driver | Yes | 0.22.1 | -- |
| PyJWT | JWT authentication | Yes | 2.10.1 | -- |
| bcrypt | Password hashing | Yes | 4.0.1 | -- |
| FastAPI | Web framework | Yes | 0.136.0 | -- |
| httpx | HTTP client | Yes | 0.28.1 | -- |
| passlib | Password hash wrapper | No | -- | Use bcrypt directly |
| python-multipart | Login form parsing | No | -- | pip install |

**Missing dependencies with no fallback:**
- passlib: Needs `pip install "passlib[bcrypt]"` -- or use bcrypt directly for simplicity
- python-multipart: Needs `pip install python-multipart` -- required by FastAPI for form-based login

**Missing dependencies with fallback:**
- None critical

## Sources

### Primary (HIGH confidence)
- PyPI registry (pip show/npm view) -- all version numbers verified in this session
- FastAPI GitHub Discussions #11345 -- python-jose deprecation discussion
- DingTalk Official Docs (open.dingtalk.com) -- webhook message types, HMAC signing, rate limits
- Ant Design Official Docs (ant.design) -- Vite setup guide

### Secondary (MEDIUM confidence)
- SQLAlchemy 2.0 asyncio extension docs -- async session patterns
- Alembic 1.18.4 docs -- async env.py configuration
- Stack Overflow answers -- SQLite WAL mode, StaticFiles catch-all
- Community blog posts -- FastAPI + React SPA serving patterns

### Tertiary (LOW confidence)
- Ant Design Pro Components 2.x compatibility with antd 6.x -- not explicitly verified against compatibility matrix
- React 19 compatibility with Pro Components -- peer dependency not verified

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all packages verified installed or latest versions checked against registries
- Architecture: HIGH -- patterns based on existing codebase structure and well-documented FastAPI/SQLAlchemy integration
- Pitfalls: HIGH -- SQLite async concurrency, StaticFiles ordering, DingTalk rate limits all verified via official docs or community

**Research date:** 2026-04-24
**Valid until:** 2026-05-24 (stable stack, 30 days)
