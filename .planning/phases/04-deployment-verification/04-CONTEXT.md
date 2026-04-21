# Phase 4: Deployment & Verification - Context

**Gathered:** 2026-04-21
**Status:** Ready for planning

<domain>
## Phase Boundary

Deploy middleware to cloud server (Uvicorn + Systemd + Nginx HTTP reverse proxy), and verify through live YiDa connector end-to-end integration test. Covers DEPL-01 (Uvicorn ASGI config), DEPL-02 (Systemd service unit), DEPL-03 (Nginx reverse proxy). HTTPS is deferred to future milestone (no domain available for Demo stage).

</domain>

<decisions>
## Implementation Decisions

### Uvicorn 启动方式
- **D-01:** 纯 uvicorn 单进程启动 — `uvicorn app.main:app --host 127.0.0.1 --port 8000`，Demo阶段请求量小，单进程足够
- **D-02:** Uvicorn 监听 127.0.0.1（仅本地），由 Nginx 反代对外暴露

### Systemd 服务配置
- **D-03:** 服务用户 www-data，工作目录 /opt/yida-kingdee-middleware — 标准 Linux 服务部署方式
- **D-04:** Systemd 服务名 `yida-kingdee.service`，配置 Restart=on-failure 自动重启
- **D-05:** 日志 journald + 文件双写 — stdout 进入 journalctl，同时配置 Python logging 输出到 /var/log/yida-kingdee/ 目录

### Nginx 反向代理
- **D-06:** Nginx 监听 80 端口（HTTP），反代到 127.0.0.1:8000 — 跳过 HTTPS（无域名，Demo阶段）
- **D-07:** Nginx 配置预留 HTTPS 升级路径 — server block 结构方便将来加 listen 443 ssl 和证书路径
- **D-08:** Nginx 配置 proxy_set_header 传递 X-Real-IP、X-Forwarded-For 等头信息

### 联调验证策略
- **D-09:** 直接通过宜搭连接器真实触发验证 — 不先手动 curl 测试
- **D-10:** 中间件代码确保接口兼容宜搭连接器请求格式，并提供调试指南文档（请求体模板、常见错误排查）
- **D-11:** 验证成功标准：宜搭连接器成功触发 → 中间件返回同步结果 → 金蝶采购订单创建成功

### Claude's Discretion
- Uvicorn 命令行参数细节（workers、timeout、access-log 等）
- Systemd unit 文件中的环境变量加载方式（EnvironmentFile vs WorkingDirectory/.env）
- Nginx 具体 proxy 参数和超时配置
- 日志文件轮转策略（logrotate 配置）
- 部署脚本具体实现方式

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Constraints
- `.planning/PROJECT.md` — Deployment target (云服务器 + Systemd/Nginx, HTTPS), tech stack constraints, token validity
- `.planning/REQUIREMENTS.md` — DEPL-01, DEPL-02, DEPL-03 acceptance criteria

### YiDa Integration
- `宜搭接口文档/HTTP连接器开发文档.md` — YiDa HTTP connector configuration: how to set up trigger URL, request body format, header injection (X-API-Key)
- `宜搭接口文档/批量获取表单实例数据.md` — YiDa batchGet API spec for verifying end-to-end data flow

### Kingdee Integration
- `金蝶接口文档/采购订单新增.md` — Full Kingdee purchase order API spec for verifying submission works live
- `金蝶接口文档/OpenAPI调用流程.md` — Kingdee API conventions, response contract

### Technical Proposal
- `项目立项与技术方案.md` — Original deployment architecture description, server requirements

### Prior Phase Context
- `.planning/phases/01-project-foundation/01-CONTEXT.md` — D-04 unified Settings, D-06 fail-fast on missing env vars, D-07 SERVER_PORT=8000, D-14 skip CORS
- `.planning/phases/03-data-flow-engine/03-CONTEXT.md` — API endpoint contract, request/response format, service module structure

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `app/main.py` — FastAPI app instance, ready for Uvicorn entry point `app.main:app`
- `app/core/config.py` — Settings class with SERVER_PORT=8000, all env vars defined
- `app/core/logging.py` — structlog JSON logging, can be extended with file handler
- `.env.example` — Template for all required environment variables

### Established Patterns
- Unified Settings class (Pydantic BaseSettings) — deployment config extends this
- structlog JSON output to stdout — add FileHandler for dual-write
- `uvicorn` already in pyproject.toml dependencies

### Integration Points
- Uvicorn loads `app.main:app` as ASGI application
- .env file in WorkingDirectory provides all config to Settings
- Nginx proxies to Uvicorn's listen address
- YiDa connector sends POST to Nginx 80 → Uvicorn 8000 → FastAPI app

</code_context>

<specifics>
## Specific Ideas

- Demo阶段没有域名，先用 HTTP 直连，将来有域名时加 Let's Encrypt + HTTPS
- 部署目标是一台云服务器，不是容器化
- 联调时宜搭那边需要配置连接器的请求体模板和 X-API-Key Header

</specifics>

<deferred>
## Deferred Ideas

- HTTPS + Let's Encrypt — 等域名就绪后在下个 milestone 配置
- Docker 容器化部署 — PROJECT.md 已标记 Demo 阶段不用，Phase 2 考虑

</deferred>

---

*Phase: 04-deployment-verification*
*Context gathered: 2026-04-21*
