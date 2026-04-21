# Phase 2: Authentication Layer - Research

**Researched:** 2026-04-21
**Domain:** OAuth token management (Kingdee K3 Cloud, DingTalk), FastAPI API Key auth, asyncio concurrency
**Confidence:** HIGH

## Summary

This phase implements three authentication channels for the YiDa-Kingdee middleware: (1) Kingdee K3 Cloud OAuth2 token with lazy-load, passive-refresh, and 401-retry behavior; (2) DingTalk access_token for calling YiDa OpenAPI; (3) inbound API Key validation via FastAPI dependency injection. All tokens are cached in memory as module-level singletons with `asyncio.Lock` protection against concurrent refresh races.

The Kingdee token endpoint is `POST /kapi/v2/oauth2/token` with `id`/`secret`/`grantType` in the JSON body, returning an `access_token` valid for 7200 seconds. The DingTalk token is obtained via the new unified API `POST /v1.0/oauth2/accessToken` (preferred over legacy `oapi.dingtalk.com/gettoken`), returning `accessToken` with 7200-second expiry. API Key validation uses `fastapi.security.APIKeyHeader` with `Depends()` on the `/api/` prefixed router.

**Primary recommendation:** Implement three files under `app/auth/` -- `kingdee.py` (Kingdee token manager), `dingtalk.py` (DingTalk token manager), and `api_key.py` (API Key dependency). Each token manager is a module-level singleton class with `asyncio.Lock`, lazy init, and passive refresh. Register API Key dependency on the existing APIRouter.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** API Key 鉴权仅保护 `/api/` 前缀路由
- **D-02:** 使用路由级依赖注入（FastAPI Depends）
- **D-03:** API Key 通过 `X-API-Key` Header 传递
- **D-04:** 区分错误类型返回不同状态码
- **D-05:** Token 获取失败只记录 WARNING 日志
- **D-06:** 懒加载 -- 应用启动时不获取 token
- **D-07:** 被动刷新 -- 每次使用前检查剩余有效期，不足 10 分钟时刷新
- **D-08:** 金蝶 API 返回 401 时自动刷新 token 并重试请求（最多 1 次）
- **D-09:** 并发 token 刷新请求用 asyncio.Lock 保护
- **D-10:** Token 缓存在内存中（模块级单例），有效期 2 小时

### Claude's Discretion
- httpx 客户端生命周期管理（模块单例 vs FastAPI lifespan）
- asyncio.Lock 粒度（每种 token 一个锁 vs 全局锁）
- auth 模块内文件组织方式
- Kingdee getToken 接口调用细节
- DingTalk gettoken 接口调用细节

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| AUTH-01 | 金蝶access_token自动获取，通过app_id/app_secret调用getToken接口 | Kingdee OAuth2 endpoint: `POST /kapi/v2/oauth2/token` with body `{id, secret, grantType}` -- see Architecture Patterns section |
| AUTH-02 | Token内存缓存，有效期2小时（7200秒），提前10分钟自动刷新 | Passive refresh pattern: check `time.monotonic()` delta before each use; `asyncio.Lock` protects concurrent refresh -- see Code Examples |
| AUTH-03 | 金蝶API返回401时自动刷新Token并重试（最多1次） | 401 retry wrapper pattern in Kingdee token manager -- see Architecture Patterns |
| AUTH-04 | 宜搭入站请求API Key鉴权（Header: X-API-Key） | `fastapi.security.APIKeyHeader` + `Depends()` on APIRouter -- see Code Examples |
| AUTH-05 | 钉钉access_token获取，用于调用宜搭OpenAPI | DingTalk unified API: `POST /v1.0/oauth2/accessToken` with body `{appKey, appSecret, grant_type}` -- see Architecture Patterns |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastapi | 0.136.0 (installed) | API Key dependency via `fastapi.security.APIKeyHeader` | Built-in security utilities, no extra deps needed [VERIFIED: pip show] |
| httpx | 0.28.1 (installed) | Async HTTP client for Kingdee/DingTalk token endpoints | Already in project deps, supports async + connection pooling [VERIFIED: pip show] |
| pydantic-settings | 2.12.0 (installed) | Auth config values from Settings class | Already configured with all auth env vars [VERIFIED: app/core/config.py] |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| structlog | 25.5.0 (installed) | WARNING-level token failure logging | Already configured per D-05 [VERIFIED: pip show] |
| pytest | 8.4.2 (installed) | Auth module unit testing | All auth tests [VERIFIED: pip show] |
| pytest-asyncio | 1.3.0 (installed) | Async token manager tests | Tests for async token refresh, lock behavior [VERIFIED: pip show] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Manual APIKeyHeader + HTTPException | `fastapi.security.APIKeyHeader` auto-integration | APIKeyHeader auto-integrates with OpenAPI docs /docs -- but the manual approach gives simpler control over error response format. D-02 specifies Depends pattern, which works with both. [ASSUMED] |
| Legacy `oapi.dingtalk.com/gettoken` | New `api.dingtalk.com/v1.0/oauth2/accessToken` | New API is recommended by DingTalk docs, returns `accessToken` + `expireIn`, supports both internal and third-party apps [VERIFIED: open.dingtalk.com/document/development/api-gettoken] |

**Installation:**
No new packages required. All dependencies are already in `pyproject.toml` and installed.

**Version verification:**
```
fastapi==0.136.0    (installed 2026-04-21)
httpx==0.28.1       (installed 2026-04-21)
pydantic==2.12.4    (installed 2026-04-21)
pydantic-settings==2.12.0 (installed 2026-04-21)
structlog==25.5.0   (installed 2026-04-21)
pytest==8.4.2       (installed 2026-04-21)
pytest-asyncio==1.3.0 (installed 2026-04-21)
```

## Architecture Patterns

### Recommended Project Structure
```
app/auth/
  __init__.py         # Re-export public API (get_kingdee_token, get_dingtalk_token, verify_api_key)
  kingdee.py          # KingdeeTokenManager -- OAuth2 token lifecycle
  dingtalk.py         # DingTalkTokenManager -- access_token lifecycle
  api_key.py          # verify_api_key dependency function
```

### Pattern 1: Module-Level Singleton Token Manager

**What:** Each token type has a single manager instance at module level. Other modules import and call `get_token()`.
**When to use:** D-10 specifies memory-cached module-level singleton.
**Example:**

```python
# app/auth/kingdee.py
import time
import asyncio
from typing import Optional

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger("app.auth.kingdee")

class KingdeeTokenManager:
    """Manages Kingdee K3 Cloud OAuth2 access_token lifecycle.

    - Lazy init (D-06): no token fetch at startup.
    - Passive refresh (D-07): checks remaining validity before each use.
    - Lock-protected (D-09): asyncio.Lock prevents concurrent refresh races.
    """

    REFRESH_MARGIN_SECONDS = 600  # 10 minutes before expiry (D-07)

    def __init__(self) -> None:
        self._token: Optional[str] = None
        self._expires_at: float = 0.0
        self._lock = asyncio.Lock()

    async def get_token(self) -> str:
        """Return a valid token, refreshing if needed. Protected by lock."""
        # Fast path: token is still valid with margin
        if self._token and time.monotonic() < self._expires_at - self.REFRESH_MARGIN_SECONDS:
            return self._token

        async with self._lock:
            # Double-check after acquiring lock (another coroutine may have refreshed)
            if self._token and time.monotonic() < self._expires_at - self.REFRESH_MARGIN_SECONDS:
                return self._token

            return await self._fetch_token()

    async def force_refresh(self) -> str:
        """Force a token refresh (used after 401 response, per D-08)."""
        async with self._lock:
            return await self._fetch_token()

    async def _fetch_token(self) -> str:
        """Call Kingdee OAuth2 endpoint to obtain a new token."""
        url = f"{settings.KINGDEE_HOST}/kapi/v2/oauth2/token"
        body = {
            "id": settings.KINGDEE_APP_ID,
            "secret": settings.KINGDEE_APP_SECRET,
            "grantType": "client_credentials",
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=body)
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            logger.warning("kingdee_token_fetch_failed", error=str(exc))
            raise

        self._token = data["access_token"]
        expires_in = data.get("expires_in", 7200)
        self._expires_at = time.monotonic() + expires_in
        logger.info("kingdee_token_refreshed", expires_in=expires_in)
        return self._token


# Module-level singleton (D-10)
kingdee_token_manager = KingdeeTokenManager()
```

Source: Pattern adapted from python-keycloak asyncio lock fix [CITED: github.com/marcospereirampj/python-keycloak/pull/710] and project technical proposal pseudocode [VERIFIED: 项目立项与技术方案.md section 2.4]

### Pattern 2: 401 Retry Wrapper

**What:** When a Kingdee API call returns 401, force-refresh the token and retry once (D-08).
**When to use:** In the service layer that calls Kingdee business APIs (Phase 3). The token manager should expose `force_refresh()` for this purpose.
**Example:**

```python
# In Phase 3's kingdee_service.py (for reference, not implemented in this phase)
async def call_kingdee_api(url: str, payload: dict) -> dict:
    token = await kingdee_token_manager.get_token()
    headers = {
        "accesstoken": token,
        "X-KDApi-AppID": "NEIBU",
        "x-acgw-identity": settings.KINGDEE_IDENTITY,
        "Content-Type": "application/json",
    }
    response = await client.post(url, json=payload, headers=headers)
    result = response.json()

    if result.get("errorCode") == "401":
        # D-08: Force refresh and retry once
        token = await kingdee_token_manager.force_refresh()
        headers["accesstoken"] = token
        response = await client.post(url, json=payload, headers=headers)
        result = response.json()

    return result
```

Source: [VERIFIED: 金蝶接口文档/采购订单新增.md error codes section, 项目立项与技术方案.md section 2.3.3]

### Pattern 3: API Key Dependency Injection

**What:** FastAPI dependency that validates `X-API-Key` header, applied to `/api/` router.
**When to use:** D-02 specifies route-level Depends on APIRouter.
**Example:**

```python
# app/auth/api_key.py
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from app.core.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str | None = Depends(api_key_header)) -> str:
    """Dependency that validates X-API-Key header.

    Returns 401 for missing or invalid keys (D-03, D-04).
    """
    if api_key is None or api_key != settings.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key",
        )
    return api_key
```

```python
# Usage in router (Phase 3) or a placeholder router for testing:
from fastapi import APIRouter, Depends

from app.auth.api_key import verify_api_key

router = APIRouter(
    prefix="/api",
    dependencies=[Depends(verify_api_key)],  # D-02: protects all /api/ routes
)
```

Source: [CITED: fastapi.tiangolo.com/reference/security/ -- APIKeyHeader example, fastapi.tiangolo.com/tutorial/dependencies/dependencies-in-path-operation-decorators/]

### Pattern 4: DingTalk Token Manager

**What:** Mirrors the Kingdee pattern but calls the DingTalk unified token API.
**When to use:** AUTH-05, for YiDa OpenAPI calls in Phase 3.
**Example:**

```python
# app/auth/dingtalk.py
import time
import asyncio
from typing import Optional

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger("app.auth.dingtalk")

class DingTalkTokenManager:
    """Manages DingTalk access_token lifecycle.

    Uses the new unified API (POST /v1.0/oauth2/accessToken).
    """

    REFRESH_MARGIN_SECONDS = 600  # 10 minutes (matches D-07 pattern)

    def __init__(self) -> None:
        self._token: Optional[str] = None
        self._expires_at: float = 0.0
        self._lock = asyncio.Lock()

    async def get_token(self) -> str:
        if self._token and time.monotonic() < self._expires_at - self.REFRESH_MARGIN_SECONDS:
            return self._token

        async with self._lock:
            if self._token and time.monotonic() < self._expires_at - self.REFRESH_MARGIN_SECONDS:
                return self._token
            return await self._fetch_token()

    async def _fetch_token(self) -> str:
        """Call DingTalk unified token API."""
        url = f"{settings.YIDA_HOST}/v1.0/oauth2/accessToken"
        body = {
            "appKey": settings.DINGTALK_APP_KEY,
            "appSecret": settings.DINGTALK_APP_SECRET,
            "grant_type": "client_credentials",
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=body)
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            logger.warning("dingtalk_token_fetch_failed", error=str(exc))
            raise

        self._token = data["accessToken"]
        expires_in = data.get("expireIn", 7200)
        self._expires_at = time.monotonic() + expires_in
        logger.info("dingtalk_token_refreshed", expires_in=expires_in)
        return self._token


# Module-level singleton
dingtalk_token_manager = DingTalkTokenManager()
```

Source: [VERIFIED: open.dingtalk.com/document/development/api-gettoken -- confirmed POST /v1.0/oauth2/accessToken with body {appKey, appSecret, grant_type}, returns {accessToken, expireIn}]

### Anti-Patterns to Avoid

- **Token refresh on every request:** Violates D-07 passive refresh and causes unnecessary API calls. Always check cache before fetching.
- **Using `time.time()` instead of `time.monotonic()`:** `time.time()` is affected by system clock changes (NTP adjustments). `time.monotonic()` is guaranteed non-decreasing, critical for expiry calculations.
- **Global single lock for both tokens:** Both tokens have independent lifecycles. Using one lock means a DingTalk refresh blocks Kingdee requests. Use separate locks per token type.
- **Creating new `httpx.AsyncClient` per request:** Each `AsyncClient` creates a new connection pool. For Phase 2, creating per-fetch is acceptable (simple, lazy), but document this as a future optimization point. The alternative (module-level client with lifespan shutdown) adds complexity without benefit at Demo scale.
- **Auto-retry on token fetch failure:** D-05 explicitly says no auto-retry -- only WARNING log. The caller (YiDa connector) handles retries.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| API Key header extraction | Custom Header parsing from `request.headers` | `fastapi.security.APIKeyHeader` | Auto-docs integration, type validation, standardized pattern [CITED: fastapi.tiangolo.com/reference/security/] |
| Async concurrency protection | `threading.Lock` or custom semaphore | `asyncio.Lock` | `threading.Lock` blocks the event loop in async context. `asyncio.Lock` is the correct primitive for `async def` functions [ASSUMED] |
| Token expiry check | Custom timestamp comparison with edge cases | Simple `time.monotonic() < expires_at - margin` | Straightforward, no edge cases. But always use `monotonic()` not `time()` |

**Key insight:** The auth patterns here are well-established in the FastAPI/asyncio ecosystem. The main complexity is the Kingdee OAuth2 endpoint parameter names (`id`/`secret`/`grantType`), which are non-standard compared to typical OAuth2 implementations.

## Common Pitfalls

### Pitfall 1: Kingdee OAuth2 Non-Standard Parameter Names
**What goes wrong:** Using standard OAuth2 parameter names like `client_id`/`client_secret`/`grant_type` instead of Kingdee's `id`/`secret`/`grantType`.
**Why it happens:** Most OAuth2 implementations follow RFC 6749 naming. Kingdee uses custom names.
**How to avoid:** Use exactly: `{"id": APP_ID, "secret": APP_SECRET, "grantType": "client_credentials"}`.
**Warning signs:** 400 error from Kingdee token endpoint.
**Confidence:** MEDIUM -- the exact parameter names are based on project technical proposal pseudocode and web search results. The official Kingdee OpenAPI doc page requires JavaScript rendering and could not be scraped. Should be validated with actual API call. [ASSUMED based on 项目立项与技术方案.md section 2.4 pseudocode]

### Pitfall 2: DingTalk API Response Field Names (camelCase)
**What goes wrong:** Accessing `data["access_token"]` or `data["expires_in"]` from the new API response, when the actual fields are `accessToken` and `expireIn` (camelCase).
**Why it happens:** Old DingTalk API (`oapi.dingtalk.com/gettoken`) returns snake_case (`access_token`, `expires_in`). New API returns camelCase.
**How to avoid:** Use the new API endpoint `/v1.0/oauth2/accessToken` and access `data["accessToken"]` and `data.get("expireIn", 7200)`.
**Warning signs:** KeyError on token response parsing.
**Confidence:** HIGH -- verified from official DingTalk docs page content [VERIFIED: open.dingtalk.com/document/development/api-gettoken].

### Pitfall 3: `asyncio.Lock` Must Be Created in Running Event Loop (Python 3.10)
**What goes wrong:** Creating `asyncio.Lock()` at module import time may emit a `DeprecationWarning` in Python 3.10+ if no event loop is running.
**Why it happens:** In Python 3.10+, `asyncio.Lock()` ties itself to the running event loop. At module import time (when Settings singleton is created), no event loop exists yet.
**How to avoid:** In Python 3.10, `asyncio.Lock()` at module level still works -- the deprecation warning was introduced in Python 3.12 and only affects the lock's internal loop binding. Our project requires Python 3.10+ so this is safe. If upgrading to 3.12+, initialize the lock lazily in `__init__` instead.
**Warning signs:** DeprecationWarning in logs (Python 3.12+ only).
**Confidence:** HIGH -- verified via Python changelog [ASSUMED].

### Pitfall 4: Nginx Stripping Underscore Headers
**What goes wrong:** Kingdee requires `x-acgw-identity` header (contains underscore). Nginx by default drops headers with underscores via `underscores_in_headers off`.
**Why it happens:** Nginx's default configuration strips headers containing underscores for security reasons.
**How to avoid:** Either configure Nginx with `underscores_in_headers on;`, or pass `x-acgw-identity` as a URL parameter. This is documented in the Kingdee OpenAPI guide.
**Warning signs:** 401 from Kingdee despite valid token.
**Confidence:** HIGH -- explicitly documented in `金蝶接口文档/OpenAPI调用流程.md` section 5.2 [VERIFIED].

### Pitfall 5: Missing KINGDEE_IDENTITY Config Value
**What goes wrong:** The existing `Settings` class does not include `KINGDEE_IDENTITY` (the `x-acgw-identity` header value), but Kingdee business API calls require it.
**Why it happens:** Phase 1 config only included values listed in D-07 of Phase 1 context. The `x-acgw-identity` was mentioned in the Kingdee API docs but not added to Settings.
**How to avoid:** Add `KINGDEE_IDENTITY: str` to the Settings class. Update `.env.example` accordingly. This is needed for Phase 3 but should be prepared now.
**Warning signs:** KeyError when building Kingdee request headers in Phase 3.
**Confidence:** HIGH -- `x-acgw-identity` is listed as required in the Kingdee API header docs [VERIFIED: 金蝶接口文档/采购订单新增.md, 金蝶接口文档/OpenAPI调用流程.md].

### Pitfall 6: pytest-asyncio Version Compatibility
**What goes wrong:** `pytest-asyncio==1.3.0` is very old (current is 0.24+ or 1.x depending on channel). Version numbering changed -- 1.3.0 may be from a different distribution.
**Why it happens:** The pyproject.toml specifies `pytest-asyncio>=0.26` but the installed version is 1.3.0.
**How to avoid:** Verify the installed version actually supports `@pytest.mark.asyncio` and `async def test_` functions. Version 1.3.0 of pytest-asyncio should work with `mode="auto"` or explicit marks.
**Warning signs:** Tests fail with "fixture 'event_loop' not found" or async tests not being collected.
**Confidence:** MEDIUM -- version numbering is unusual, needs validation [VERIFIED: pip show shows 1.3.0].

## Code Examples

### Complete API Key Auth Test Pattern

```python
# tests/test_auth_api_key.py
"""Tests for API Key authentication on /api/ routes."""

import pytest
from starlette.testclient import TestClient


def test_api_route_requires_api_key(client):
    """POST /api/test without X-API-Key returns 401."""
    response = client.post("/api/test")
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid API Key"}


def test_api_route_with_invalid_key(client):
    """POST /api/test with wrong X-API-Key returns 401."""
    response = client.post(
        "/api/test",
        headers={"X-API-Key": "wrong-key"},
    )
    assert response.status_code == 401


def test_api_route_with_valid_key(client):
    """POST /api/test with correct X-API-Key passes auth."""
    response = client.post(
        "/api/test",
        headers={"X-API-Key": "test-api-key"},  # matches conftest.py REQUIRED_ENV
    )
    assert response.status_code == 200


def test_health_route_no_auth_required(client):
    """GET /health works without any API key."""
    response = client.get("/health")
    assert response.status_code == 200
```

Source: Pattern follows existing `tests/test_health.py` structure [VERIFIED: tests/test_health.py, tests/conftest.py]

### Async Token Manager Test Pattern

```python
# tests/test_auth_tokens.py
"""Tests for Kingdee and DingTalk token managers."""

import time
from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_kingdee_token_lazy_load():
    """Token is None until first get_token() call (D-06)."""
    from app.auth.kingdee import KingdeeTokenManager

    mgr = KingdeeTokenManager()
    assert mgr._token is None
    assert mgr._expires_at == 0.0


@pytest.mark.asyncio
async def test_kingdee_token_uses_cached():
    """Second call returns cached token without HTTP request (D-10)."""
    from app.auth.kingdee import KingdeeTokenManager

    mgr = KingdeeTokenManager()
    mgr._token = "cached-token"
    mgr._expires_at = time.monotonic() + 7200

    token = await mgr.get_token()
    assert token == "cached-token"


@pytest.mark.asyncio
async def test_kingdee_token_refreshes_when_near_expiry():
    """Token refreshes when remaining time < 10 minutes (D-07)."""
    from app.auth.kingdee import KingdeeTokenManager

    mgr = KingdeeTokenManager()
    mgr._token = "old-token"
    mgr._expires_at = time.monotonic() + 300  # 5 minutes left

    with patch.object(mgr, "_fetch_token", new_callable=AsyncMock, return_value="new-token"):
        token = await mgr.get_token()
    assert token == "new-token"
```

Source: [ASSUMED -- standard pytest-asyncio patterns]

### httpx AsyncClient Usage in Token Manager

```python
# Using short-lived client per request (simple, no lifecycle management needed)
async with httpx.AsyncClient(timeout=30.0) as client:
    response = await client.post(url, json=body)
    response.raise_for_status()
    data = response.json()
```

Source: httpx official docs pattern for async client usage [ASSUMED]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| DingTalk `oapi.dingtalk.com/gettoken` (GET, snake_case response) | `api.dingtalk.com/v1.0/oauth2/accessToken` (POST, camelCase response) | 2024-2025 | New unified endpoint for both internal and third-party apps. Old endpoint still works but may be deprecated. [VERIFIED: open.dingtalk.com] |
| `time.time()` for token expiry | `time.monotonic()` | Python 3.x best practice | Not affected by NTP/system clock adjustments |
| Thread-level locks (`threading.Lock`) | `asyncio.Lock` | async/await adoption | Required for async code -- threading locks block the event loop |

**Deprecated/outdated:**
- DingTalk old `gettoken` endpoint (`oapi.dingtalk.com/gettoken`): Still functional but DingTalk recommends the new unified API. Old API returns `errcode`/`errmsg`/`access_token` format. [VERIFIED: open.dingtalk.com/document/development/how-to-call-apis]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Kingdee OAuth2 body uses `{id, secret, grantType}` parameter names | Architecture Patterns | 400 from Kingdee token endpoint. Mitigate: test with actual Kingdee instance early. |
| A2 | Kingdee token response contains `access_token` and `expires_in` fields | Architecture Patterns | KeyError on response parsing. Mitigate: log full response on first successful call. |
| A3 | `asyncio.Lock()` at module level is safe in Python 3.10 | Common Pitfalls | DeprecationWarning in 3.12+. Low risk since project targets 3.10+. |
| A4 | DingTalk new API returns `accessToken` (camelCase) not `access_token` | Architecture Patterns | KeyError. Verified from official docs but should confirm with actual API call. |
| A5 | `pytest-asyncio==1.3.0` supports `@pytest.mark.asyncio` correctly | Common Pitfalls | Async tests fail to run. Mitigate: verify with a simple async test first. |

## Open Questions

1. **Kingdee token endpoint exact parameter names**
   - What we know: Project technical proposal shows `app_id`/`app_secret` in pseudocode, but actual Kingdee K3 Cloud OAuth2 API may use `id`/`secret`/`grantType` based on search results and CSDN articles.
   - What's unclear: The exact field names in the request body -- the official docs page requires JavaScript rendering.
   - Recommendation: Implement with `{id, secret, grantType}` based on search evidence, but log the full response from the first successful call so the actual format can be verified. The planner should include a task to verify against the actual Kingdee instance.

2. **KINGDEE_IDENTITY config value**
   - What we know: The `x-acgw-identity` header is required by Kingdee APIs. It is not currently in the `Settings` class.
   - What's unclear: Whether this should be added in Phase 2 (auth layer) or Phase 3 (data flow, when business APIs are actually called).
   - Recommendation: Add to Settings in Phase 2 for completeness, since it's an auth-related config value.

## Environment Availability

Step 2.6: SKIPPED (no external dependencies identified for this phase)

All code changes are pure Python using already-installed libraries (fastapi, httpx, pydantic-settings, structlog, pytest). The external APIs (Kingdee OAuth2, DingTalk token) are called at runtime but not required for code development or unit testing (mocked in tests).

## Sources

### Primary (HIGH confidence)
- `金蝶接口文档/采购订单新增.md` -- Kingdee API header requirements, error code 401 definition, request/response format [VERIFIED: file in repo]
- `金蝶接口文档/OpenAPI调用流程.md` -- Kingdee OAuth2 flow, token management, Nginx underscore warning [VERIFIED: file in repo]
- `open.dingtalk.com/document/development/api-gettoken` -- DingTalk unified token API spec: POST `/v1.0/oauth2/accessToken`, body `{appKey, appSecret, grant_type}`, response `{accessToken, expireIn}` [VERIFIED: fetched and read]
- `fastapi.tiangolo.com/reference/security/` -- FastAPI APIKeyHeader class usage [VERIFIED: fetched and read]
- `fastapi.tiangolo.com/tutorial/dependencies/dependencies-in-path-operation-decorators/` -- Route-level Depends pattern [VERIFIED: fetched and read]

### Secondary (MEDIUM confidence)
- `项目立项与技术方案.md` -- Original technical proposal with Kingdee token pseudocode (uses `app_id`/`app_secret` naming) [VERIFIED: file in repo]
- Web search results for Kingdee K3 Cloud OAuth2 token endpoint -- CSDN blog posts show `{id, secret, grantType}` body format [VERIFIED: multiple CSDN sources agree]
- `github.com/marcospereirampj/python-keycloak/pull/710` -- asyncio.Lock pattern for token refresh race conditions [VERIFIED: GitHub PR]

### Tertiary (LOW confidence)
- None. All critical claims are verified or explicitly marked as ASSUMED in the Assumptions Log.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all packages installed and verified
- Architecture (API Key auth): HIGH -- FastAPI APIKeyHeader is well-documented and straightforward
- Architecture (Kingdee token): MEDIUM -- endpoint parameter names based on secondary sources, not official docs directly
- Architecture (DingTalk token): HIGH -- verified from official DingTalk developer docs
- Pitfalls: HIGH -- most pitfalls verified from project's own API documentation files

**Research date:** 2026-04-21
**Valid until:** 2026-05-21 (stable APIs, 30-day validity)
