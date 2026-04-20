<!-- GSD:project-start source:PROJECT.md -->
## Project

**宜搭-金蝶中间件**

一套Python中间件服务（FastAPI），解决钉钉宜搭低代码平台与金蝶K3 Cloud ERP系统之间的数据互通问题。核心痛点是宜搭连接器无法在请求体中构造和传递嵌套的JSON数组结构（如金蝶采购订单的billentry明细行数组），本中间件作为数据桥梁，接收宜搭触发的请求，查询宜搭表单数据，清洗转换后组装金蝶API所需的嵌套结构并提交。

面向企业数字化转型场景，使用者是企业的IT管理员和业务开发人员。

**Core Value:** 宜搭通过HTTP连接器触发中间件，中间件自动完成"查询宜搭表单 → 数据归纳清洗 → 组装金蝶JSON → 提交采购订单"的端到端流程，打通业务闭环。

### Constraints

- **Tech Stack**: Python 3.10+ / FastAPI / httpx / Pydantic — 技术方案文档已确定
- **鉴权**: 宜搭→中间件用API Key，中间件→宜搭用钉钉access_token，中间件→金蝶用金蝶access_token
- **金蝶API**: 采购订单新增路径 `pm/pm_purorderbill/add`，AppID为`NEIBU`
- **Token有效期**: 金蝶access_token有效期2小时（7200秒）
- **部署**: 云服务器 + Systemd/Nginx，HTTPS
<!-- GSD:project-end -->

<!-- GSD:stack-start source:research/STACK.md -->
## Technology Stack

## Recommended Stack
### Backend Framework
| Component | Choice | Version | Rationale | Confidence |
|-----------|--------|---------|-----------|------------|
| Web Framework | FastAPI | 0.115+ | 异步支持、自动OpenAPI文档、Pydantic数据校验、类型提示强 | High |
| HTTP Client | httpx | 0.28+ | 支持async、与FastAPI配合最佳、连接池管理 | High |
| Data Validation | Pydantic v2 | 2.10+ | FastAPI内置、自动校验请求/响应结构、序列化高效 | High |
| Env Config | python-dotenv | 1.0+ | .env文件管理敏感配置（API Key、Secret） | High |
### Logging & Monitoring
| Component | Choice | Version | Rationale | Confidence |
|-----------|--------|---------|-----------|------------|
| Logging | Python logging + structlog | 24.0+ | 结构化日志输出，Phase 2升级为入库存储 | Medium |
| ASGI Server | Uvicorn | 0.34+ | 高性能ASGI服务器，生产环境稳定 | High |
### Deployment
| Component | Choice | Version | Rationale | Confidence |
|-----------|--------|---------|-----------|------------|
| Process Manager | Systemd | — | Linux标准服务管理，简单可靠 | High |
| Reverse Proxy | Nginx | 1.24+ | HTTPS终结、负载均衡、静态文件服务 | High |
| Python | CPython | 3.10+ | 类型提示完善、match语法、性能提升 | High |
### What NOT to Use
| Rejected | Why |
|----------|-----|
| Flask | 不原生支持async，API文档需额外库 |
| requests | 不支持异步，会阻塞FastAPI事件循环 |
| Django | 全功能框架过重，中间件场景不需要ORM/模板等 |
| Celery | Demo阶段无需任务队列，同步调用即可 |
| Docker | Demo阶段增加复杂度，云服务器直接部署更高效 |
## Dependency Summary
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->
## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, or `.github/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
