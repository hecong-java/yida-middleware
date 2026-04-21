# Phase 2: Authentication Layer - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-21
**Phase:** 02-authentication-layer
**Areas discussed:** API Key 保护范围, 认证失败响应格式, Token 刷新时机

---

## API Key 保护范围

| Option | Description | Selected |
|--------|-------------|----------|
| 仅保护 /api/ 路由 | /health 和 /docs 免认证，运维可免认证检查健康状态 | ✓ |
| 全局保护所有路由 | 最严格，但运维监控也需带 API Key | |
| 逐路由声明式 | 用 FastAPI Depends 逐个路由声明，最灵活但手动管理 | |

**User's choice:** 仅保护 /api/ 路由
**Notes:** 用路由级依赖注入（APIRouter dependencies=[Depends(verify_api_key)]）而非中间件实现

---

## 认证失败响应格式

| Option | Description | Selected |
|--------|-------------|----------|
| 区分错误类型 | API Key 无效→401, 金蝶 token 失败→503, 钉钉 token 失败→503 | ✓ |
| 统一 401 响应 | 简单但调用方无法区分问题来源 | |

**User's choice:** 区分错误类型
**Notes:** Token 获取失败只记录 WARNING 日志不自动重试

---

## Token 刷新时机

| Option | Description | Selected |
|--------|-------------|----------|
| 懒加载（首次请求时获取） | 启动快，代码简单，首次请求稍慢 | ✓ |
| 启动时立即获取 | 启动时就能发现凭据配置错误 | |

**User's choice:** 懒加载
**Notes:** 无

---

## Token 刷新机制

| Option | Description | Selected |
|--------|-------------|----------|
| 使用前检查（被动刷新） | 每次使用前检查有效期，不足10分钟刷新。简单可靠 | ✓ |
| 后台定时任务（主动刷新） | 更复杂但 token 永远不会过期 | |

**User's choice:** 使用前检查（被动刷新）
**Notes:** 无

---

## Claude's Discretion

- httpx 客户端生命周期管理
- asyncio.Lock 粒度
- auth 模块内文件组织方式
- Kingdee/DingTalk getToken 接口调用细节

## Deferred Ideas

None
