# Phase 2: Authentication Layer - Context

**Gathered:** 2026-04-21
**Status:** Ready for planning

<domain>
## Phase Boundary

Three authentication channels: Kingdee K3 Cloud token lifecycle (get/cache/refresh/retry on 401), DingTalk access_token for YiDa OpenAPI calls, and API Key inbound validation for YiDa connector requests. Covers AUTH-01 through AUTH-05. Data flow and business logic are separate phases.

</domain>

<decisions>
## Implementation Decisions

### API Key Protection Scope
- **D-01:** API Key 鉴权仅保护 `/api/` 前缀路由 — `/health` 和 `/docs` 免认证
- **D-02:** 使用路由级依赖注入（FastAPI Depends）实现 — 在 APIRouter 上声明 `dependencies=[Depends(verify_api_key)]`，新增 /api/ 路由自动受保护
- **D-03:** API Key 通过 `X-API-Key` Header 传递（AUTH-04 已定义），无效时返回 401 + `{"detail": "Invalid API Key"}`

### Auth Failure Response Format
- **D-04:** 区分错误类型返回不同状态码：API Key 无效 → 401；金蝶 token 获取失败 → 503 + `{"detail": "Kingdee auth unavailable"}`；钉钉 token 获取失败 → 503 + `{"detail": "DingTalk auth unavailable"}`
- **D-05:** Token 获取失败只记录 WARNING 日志（含错误详情），不自动重试 — 调用方（宜搭连接器）负责重试

### Token Lifecycle
- **D-06:** 懒加载 — 应用启动时不获取 token，首次请求时才触发获取。启动快，代码简单
- **D-07:** 被动刷新 — 每次使用前检查剩余有效期，不足 10 分钟时刷新（AUTH-02 已定义提前 10 分钟）
- **D-08:** 金蝶 API 返回 401 时自动刷新 token 并重试请求（最多 1 次，AUTH-03 已定义）
- **D-09:** 并发 token 刷新请求用 asyncio.Lock 保护（AUTH-05 已定义防竞态条件）
- **D-10:** Token 缓存在内存中（模块级单例），有效期 2 小时（AUTH-02 已定义 7200 秒）

### Claude's Discretion
- httpx 客户端生命周期管理（模块单例 vs FastAPI lifespan）
- asyncio.Lock 粒度（每种 token 一个锁 vs 全局锁）
- auth 模块内文件组织方式
- Kingdee getToken 接口调用细节
- DingTalk gettoken 接口调用细节

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Kingdee Authentication
- `金蝶接口文档/采购订单新增.md` — Kingdee API 请求头要求（accesstoken、X-KDApi-AppID、x-acgw-identity），401 错误码说明

### Project Constraints
- `.planning/PROJECT.md` — Tech stack constraints (Python 3.10+, FastAPI, httpx, Pydantic), authentication scheme, Kingdee AppID=NEIBU
- `.planning/REQUIREMENTS.md` — AUTH-01 through AUTH-05 acceptance criteria

### Prior Phase Context
- `.planning/phases/01-project-foundation/01-CONTEXT.md` — Config management (D-04 unified Settings, D-07 all config values), logging design (D-11 auth failures = WARNING), directory structure

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `app/core/config.py` — Settings 类已包含所有认证相关配置：API_KEY, KINGDEE_HOST, KINGDEE_APP_ID, KINGDEE_APP_SECRET, DINGTALK_APP_KEY, DINGTALK_APP_SECRET, DINGTALK_HOST, YIDA_HOST
- `app/core/logging.py` — structlog JSON 日志已配置，get_logger 可直接使用
- `app/auth/__init__.py` — 空目录，已预留 auth 模块位置
- `app/main.py` — FastAPI 应用实例和中间件注册模式

### Established Patterns
- Pydantic BaseSettings 用于配置 — 新增 auth 相关配置不需要额外模块
- ASGI middleware 模式 — RequestLoggingMiddleware 已建立中间件注册方式
- 路由使用 APIRouter — health router 已在 app/routers/health.py 中注册
- structlog.get_logger() 获取日志实例

### Integration Points
- Phase 3 将在 service 层调用 auth 模块获取 token，注入到金蝶/钉钉 API 请求头
- Phase 3 的 `/api/purchase-order/sync` 路由将自动受 API Key 依赖注入保护
- app/main.py 需要注册新的 auth router（如果有的话）或导入 auth 依赖

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches following FastAPI and httpx best practices.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 02-authentication-layer*
*Context gathered: 2026-04-21*
