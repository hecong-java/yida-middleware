# 宜搭-金蝶中间件

## What This Is

一套Python中间件服务（FastAPI），解决钉钉宜搭低代码平台与金蝶K3 Cloud ERP系统之间的数据互通问题。核心痛点是宜搭连接器无法在请求体中构造和传递嵌套的JSON数组结构（如金蝶采购订单的billentry明细行数组），本中间件作为数据桥梁，接收宜搭触发的请求，查询宜搭表单数据，清洗转换后组装金蝶API所需的嵌套结构并提交。

面向企业数字化转型场景，使用者是企业的IT管理员和业务开发人员。

## Core Value

宜搭通过HTTP连接器触发中间件，中间件自动完成"查询宜搭表单 → 数据归纳清洗 → 组装金蝶JSON → 提交采购订单"的端到端流程，打通业务闭环。

## Requirements

### Validated

- [x] 完整的请求/响应日志记录 — Validated in Phase 01: Project Foundation (structured JSON logging middleware)
- [x] 宜搭侧API Key简单鉴权 — Validated in Phase 02: Authentication Layer (X-API-Key via FastAPI dependency injection)
- [x] 金蝶Token自动获取、缓存与刷新（有效期2小时，提前10分钟刷新） — Validated in Phase 02: Authentication Layer (KingdeeTokenManager with lazy load + passive refresh)

### Validated

- [x] 宜搭可通过HTTP连接器触发中间件，传递formUuid和formInstanceIdList — Validated in Phase 03: Data Flow Engine (POST /api/purchase-order/sync endpoint)
- [x] 中间件可调用宜搭OpenAPI查询完整表单数据 — Validated in Phase 03: Data Flow Engine (yida_service.py batchGet integration)
- [x] 中间件可将宜搭表单字段映射为金蝶采购订单格式（含billentry数组） — Validated in Phase 03: Data Flow Engine (transform.py with HEADER_MAP/ENTRY_MAP)
- [x] 中间件可调用金蝶采购订单新增接口完成数据提交 — Validated in Phase 03: Data Flow Engine (kingdee_service.py with 401 retry)

### Active

(No active requirements — all phases complete)

### Validated

- [x] YiDa组件自动发现与类型感知字段映射 — Validated in Phase 06: YiDa Component Mapping (fetch_form_components + TYPE_CONVERTERS registry)
- [x] 多步骤链式执行引擎（支持步骤间数据传递、重试/超时、4种触发/目标组合） — Validated in Phase 06: YiDa Component Mapping (step_executor.py with ${stepN.fieldName} syntax)
- [x] 金蝶字段目录AutoComplete与映射配置UI重构 — Validated in Phase 06: YiDa Component Mapping (two-column layout with sync button, type icons, AutoComplete)
- [x] 步骤链可视化编辑器（拖拽排序、步骤配置、测试功能） — Validated in Phase 06: YiDa Component Mapping (Steps.tsx with @dnd-kit drag-sort)
- [x] 7个Admin API端点（组件同步、步骤CRUD、预览/测试、金蝶字段目录） — Validated in Phase 06: Admin API Endpoints (schemes.py + dual-path sync endpoint)
- [x] 多步骤双路径同步（多步骤执行+向后兼容旧路径） — Validated in Phase 06: Admin API Endpoints (api.py multi-step + legacy)

### Validated

- [x] Web管理界面（方案CRUD、字段映射、同步日志、仪表盘、告警配置） — Validated in Phase 05: Demo (React + Ant Design admin SPA)
- [x] 数据库驱动的方案配置（替代硬编码映射） — Validated in Phase 05: Demo (SQLAlchemy + Alembic)
- [x] 异常告警机制（钉钉Webhook通知） — Validated in Phase 05: Demo (alert_service with aggregation)
- [x] 接口配置可视化管理 — Validated in Phase 05: Demo (admin Mappings page)
- [x] 幂等性支持（24h去重） — Validated in Phase 05: Demo (idempotency service)
- [x] 可部署至云服务器并通过宜搭连接器真实联调 — Validated in Phase 04: Deployment & Verification (Nginx + Systemd + live test)

### Out of Scope

- 数据归纳分组（多批次合并） — Demo阶段假设同批次传入，Phase 2扩展
- 多系统适配器（旺店通、数据中台） — Phase 3交付
- 容器化部署 — Demo阶段使用云服务器直接部署

## Context

- 钉钉宜搭低代码平台作为业务表单入口，承担数据采集工作
- 金蝶K3 Cloud作为ERP核心系统，负责采购、库存、财务等业务处理
- 宜搭连接器的Body配置不支持动态构造JSON数组对象，这是核心对接障碍
- 采购订单明细行（billentry）要求以嵌套数组形式提交多行物料信息
- 宜搭子表单数据通常以独立实例形式存在，每个实例包含公共字段+一行物料明细
- Demo阶段：宜搭每次触发的实例ID属于同一采购申请（同供应商+采购组织+日期）
- 已有金蝶和钉钉开放平台的API凭证（AppKey/AppSecret）
- 部署目标：云服务器（HTTPS）

## Constraints

- **Tech Stack**: Python 3.10+ / FastAPI / httpx / Pydantic — 技术方案文档已确定
- **鉴权**: 宜搭→中间件用API Key，中间件→宜搭用钉钉access_token，中间件→金蝶用金蝶access_token
- **金蝶API**: 采购订单新增路径 `pm/pm_purorderbill/add`，AppID为`NEIBU`
- **Token有效期**: 金蝶access_token有效期2小时（7200秒）
- **部署**: 云服务器 + Systemd/Nginx，HTTPS

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| FastAPI而非Flask | 异步支持好、自动生成API文档、类型提示强，适合接口密集型服务 | — Pending |
| httpx而非requests | 支持异步请求，与FastAPI配合最佳 | — Pending |
| API Key鉴权 | Demo阶段简单可靠，宜搭连接器Header静态注入即可 | — Pending |
| 同批次处理 | Demo阶段简化逻辑，同次触发的实例属于同一采购申请 | — Pending |
| 云服务器直接部署 | Demo阶段快速可靠，Phase 2考虑容器化 | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-27 — Milestone v1.0 complete, all 6 phases done*
