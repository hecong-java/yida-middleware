# Roadmap: 宜搭-金蝶中间件

## Overview

Build a FastAPI middleware that bridges YiDa (DingTalk low-code platform) and Kingdee K3 Cloud ERP. The journey starts with project scaffolding and configuration, then establishes all authentication channels (Kingdee token, DingTalk token, API Key inbound), then implements the core data pipeline from YiDa form query through field transformation to Kingdee purchase order submission, and finally deploys to a cloud server for live integration testing.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Project Foundation** - FastAPI skeleton, config management, structured logging
- [ ] **Phase 2: Authentication Layer** - Kingdee token lifecycle, DingTalk token, API Key inbound auth
- [ ] **Phase 3: Data Flow Engine** - YiDa query, field mapping, Kingdee submission, API endpoint
- [ ] **Phase 4: Deployment & Verification** - Uvicorn, Systemd, Nginx, HTTPS, live integration test
- [ ] **Phase 7: Configurable Kingdee API Paths** - Make target_api_path usable, configurable per-step API paths
- [x] **Phase 8: 宜搭表单回写规则模块** - 独立配置模块，支持宜搭审批通过后webhook触发中间件按预设规则回调宜搭API修改表单字段
- [x] **Phase 9: 字段映射 1:N 动态扩展** - 扩展 WritebackRule 与 Scheme 的字段映射，从 1:1 (`Record<string, string>`) 升级为 1:N，支持一个宜搭字段动态映射到多个金蝶字段，配套 UI 动态添加/删除目标字段

## Phase Details

### Phase 1: Project Foundation
**Goal**: Developers have a running FastAPI application with configuration management and structured logging ready for feature development
**Depends on**: Nothing (first phase)
**Requirements**: SETUP-01, SETUP-02, SETUP-03
**Success Criteria** (what must be TRUE):
 1. FastAPI application starts on a local port and returns a health-check response
 2. Environment variables from .env are loaded and accessible via a config module (API Key, AppKey/Secret, Host URLs)
 3. Application logs a structured JSON entry for each HTTP request with method, path, status code, and duration
 4. Project directory structure matches the layered architecture (routers/, services/, auth/, models/, utils/)
**Plans**: 2 plans

Plans:
- [x] 01-01-PLAN.md -- FastAPI skeleton, config module, and structured JSON logging
- [x] 01-02-PLAN.md -- Test suite for health endpoint, config validation, and logging middleware

### Phase 2: Authentication Layer
**Goal**: All three authentication channels work -- Kingdee token auto-refresh, DingTalk token acquisition, and API Key inbound validation
**Depends on**: Phase 1
**Requirements**: AUTH-01, AUTH-02, AUTH-03, AUTH-04, AUTH-05
**Success Criteria** (what must be TRUE):
 1. Kingdee access_token is automatically obtained via app_id/app_secret and cached in memory for its 2-hour validity
 2. Token refreshes proactively 10 minutes before expiry and retries automatically on 401 responses
 3. DingTalk access_token is obtained and usable for YiDa OpenAPI calls
 4. Inbound requests without a valid X-API-Key header are rejected with 401 status
 5. Concurrent token refresh requests are protected by a lock to prevent race conditions
**Plans**: 2 plans

Plans:
- [x] 02-01-PLAN.md -- API Key inbound auth with FastAPI Depends, /api/ route protection, tests
- [x] 02-02-PLAN.md -- Kingdee/DingTalk token managers with lazy-load, passive refresh, asyncio.Lock, tests

### Phase 3: Data Flow Engine
**Goal**: The complete end-to-end pipeline works -- receive YiDa trigger, query form data, transform to Kingdee format, submit purchase order, return result
**Depends on**: Phase 2
**Requirements**: DATA-01, DATA-02, XFORM-01, XFORM-02, XFORM-03, KING-01, KING-02, KING-03, API-01, API-02, API-03
**Success Criteria** (what must be TRUE):
 1. POST /api/purchase-order/sync accepts formUuid and formInstanceIdList, validates them via Pydantic, and returns clear 422 errors for invalid input
 2. Middleware calls YiDa batchGet API and extracts business fields (supplier code, material code, quantity) from returned form instances
 3. YiDa fields are mapped to Kingdee purchase order format with a correctly assembled billentry array containing multiple line items
 4. Middleware calls Kingdee purchase order creation API with proper headers (accesstoken, X-KDApi-AppID, x-acgw-identity) and parses the success/failure response
 5. The endpoint returns a JSON response with success/error/data fields reflecting the full sync result
**Plans**: 1 plan

Plans:
- [x] 03-01-PLAN.md -- Pydantic schemas, service modules (yida/transform/kingdee), sync endpoint wiring, integration tests

### Phase 4: Deployment & Verification
**Goal**: The middleware is deployed on a cloud server, accessible via HTTP (Nginx reverse proxy), and verified through a live YiDa connector integration test
**Depends on**: Phase 3
**Requirements**: DEPL-01, DEPL-02, DEPL-03
**Success Criteria** (what must be TRUE):
 1. Application runs as a Systemd service managed by Uvicorn and auto-restarts on failure
 2. Nginx reverse proxy forwards HTTP requests to the Uvicorn backend on 127.0.0.1:8000
 3. YiDa HTTP connector successfully triggers the middleware end-to-end and receives a sync result response
**Plans**: 2 plans

Plans:
- [x] 04-01-PLAN.md -- Systemd service unit, logrotate, dual-write logging, server setup script
- [x] 04-02-PLAN.md -- Nginx reverse proxy, YiDa connector guide, end-to-end verification

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Project Foundation | 2/2 | Complete | 2026-04-20 |
| 2. Authentication Layer | 2/2 | Complete | 2026-04-20 |
| 3. Data Flow Engine | 1/1 | Complete | 2026-04-22 |
| 4. Deployment & Verification | 2/2 | Complete | 2026-04-23 |
| 5. Admin Management System | 7/7 | Complete | 2026-04-25 |
| 6. 宜搭表单组件定义查询与字段映射增强 | 7/7 | Complete | 2026-04-27 |
| 7. Configurable Kingdee API Paths | 6/6 | Complete | 2026-04-28 |
| 8. 宜搭表单回写规则模块 | 6/6 | Complete | 2026-05-28 |
| 9. 字段映射 1:N 动态扩展 | 6/6 | Complete (2026-06-08) | 2026-06-08 |

### Phase 5: Admin Management System

**Goal:** Build a complete admin management system with React frontend and database-driven configuration, replacing hardcoded field mappings with a configurable scheme model, adding sync logging, alert notifications, and idempotency support.
**Requirements**: WEB-01, WEB-02, WEB-03, WEB-04, ADV-04
**Depends on:** Phase 4
**Plans:** 7 plans

Plans:
- [x] 05-01-PLAN.md -- Database layer: SQLAlchemy async engine, 5 ORM models, Alembic migrations, seed default admin
- [x] 05-02-PLAN.md -- Admin API: JWT auth, scheme CRUD, field mapping, sync logs, dashboard, alert config (3 tasks)
- [x] 05-03-PLAN.md -- Backend services: DingTalk webhook alert service with aggregation, idempotency service with 24h TTL
- [x] 05-04-PLAN.md -- Sync pipeline integration: refactor transform.py for dynamic mappings, modify sync endpoint to load scheme from DB
- [x] 05-05-PLAN.md -- Frontend infrastructure: Vite+React project, Ant Design, API client, routing, ProLayout shell
- [x] 05-06-PLAN.md -- Integration: FastAPI StaticFiles mount, SPA catch-all routing, end-to-end verification
- [x] 05-07-PLAN.md -- Frontend pages: Login, Dashboard, Schemes CRUD, Mappings, Logs, Alerts components

### Phase 6: 宜搭表单组件定义查询与字段映射增强

**Goal:** 实现宜搭表单组件定义自动获取、类型感知数据转换、多步骤链式执行引擎和可视化映射配置界面，覆盖39项设计决策（D-01到D-39），完成后用户可通过管理后台自动发现宜搭字段、配置多步骤API链式流程、实时预览转换结果。
**Requirements**: D-01 to D-39 (39 decisions from CONTEXT.md)
**Depends on:** Phase 5
**Plans:** 7 plans

Plans:
- [x] 06-01-PLAN.md -- Database foundation: SchemeStep + KingdeeFieldCatalog models, Alembic migration with seed data, auto-migrate existing schemes
- [x] 06-02-PLAN.md -- Backend services: fetch_form_components() for YiDa API, TYPE_CONVERTERS registry for 22 component types
- [x] 06-03-PLAN.md -- Step executor engine: sequential chain execution, ${stepN.field} data passing, retry/timeout, 4 trigger/target combos
- [x] 06-04-PLAN.md -- Admin API endpoints: sync-components, steps CRUD, preview-mapping, test-flow, kingdee-fields, dual-path sync endpoint
- [x] 06-05-PLAN.md -- Frontend mapping refactor: two-column layout, sync button, type icons, AutoComplete for Kingdee fields
- [x] 06-06-PLAN.md -- Frontend step editor: drag-sort chain editor, step config forms, test modal, route + scheme list link
- [x] 06-07-PLAN.md -- Integration verification: full backend/frontend build check, backward compatibility validation

### Phase 7: Configurable Kingdee API Paths

**Goal:** Make `target_api_path` in SchemeStep actually used by the execution pipeline. Replace hardcoded Kingdee API URLs with configurable per-step paths. Move all Kingdee-related fields from Scheme to SchemeStep. Remove auto-writeback logic. Update frontend accordingly.
**Requirements:** REQ-7.1, REQ-7.2
**Depends on:** Phase 6
**Plans:** 6 plans

Plans:
- [x] 07-01-PLAN.md -- Backend foundation: config KINGDEE_API_PREFIX + kingdee_service call_kingdee_api refactor
- [x] 07-02-PLAN.md -- Database layer: Scheme model simplification, SchemeStep extension, Alembic migration
- [x] 07-03-PLAN.md -- Execution pipeline: step_executor, webhook_service, transform use call_kingdee_api with target_api_path
- [x] 07-04-PLAN.md -- Admin API + sync endpoint: scheme CRUD simplification, step field extension, sync endpoint cleanup
- [x] 07-05-PLAN.md -- Frontend simplification: Create.tsx, List.tsx, Mappings.tsx redirect
- [x] 07-06-PLAN.md -- Frontend step editor: Steps.tsx 4 new fields, API config section, validation

### Phase 8: 宜搭表单回写规则模块

**Goal:** 实现独立于现有方案/步骤系统的"回写规则"配置模块。宜搭流程表单审批通过后通过webhook回调中间件，中间件按预设的简单映射规则调用宜搭API修改本表单记录的指定字段。支持动态配置规则（目标表单、触发事件、字段映射），提供管理界面进行增删改查。
**Depends on:** Phase 6（复用 yida_service 的表单更新API和 fetch_form_components）
**Requirements:** WR-01（回写规则数据模型）、WR-02（webhook触发入口）、WR-03（回写执行逻辑）、WR-04（管理界面）
**Success Criteria** (what must be TRUE):
 1. WritebackRule数据库模型已创建并完成迁移，包含规则名、表单UUID、webhook token、触发事件、字段映射JSON、启用状态等字段
 2. 宜搭审批通过后回调 `/api/yida-writeback/webhook/{token}`，中间件能正确匹配规则并执行字段更新
 3. 字段映射支持固定值类型，能正确调用 yida_service.update_form_instance() 更新指定字段
 4. 管理后台提供回写规则的完整CRUD操作界面，支持字段映射可视化配置
 5. 每次回写操作记录WritebackLog审计日志
**Plans:** 6 plans

Plans:
- [x] 08-01-PLAN.md -- Database layer: WritebackRule + WritebackLog ORM models, Alembic migration
- [x] 08-02-PLAN.md -- Admin API CRUD: writeback-rules 增删改查, 日志查询, 组件同步
- [x] 08-03-PLAN.md -- Webhook 端点: /api/yida-writeback/webhook/{token}, 规则匹配, 字段更新
- [x] 08-04-PLAN.md -- Frontend infrastructure: 路由、菜单、API 客户端
- [x] 08-05-PLAN.md -- Frontend page: 列表页 + 弹窗编辑 + 左右双栏映射
- [x] 08-06-PLAN.md -- Integration verification: 全流程端到端验证

### Phase 9: 字段映射 1:N 动态扩展

**Goal:** 升级 WritebackRule 与 Scheme 的字段映射结构，从当前的 1:1 (`Record<string, string>`) 扩展为 1:N，使一个宜搭字段可以动态映射到多个金蝶字段；前端管理界面支持动态添加/删除目标字段，转换与回写执行逻辑能正确处理多目标字段。
**Depends on:** Phase 8（复用 yida_service 与 fetch_form_components；WritebackRule 的字段映射是主要改造点）
**Requirements:** 待讨论/规划阶段确定（候选：MAP2N-01 数据模型、MAP2N-02 向后兼容迁移、MAP2N-03 前端动态 UI、MAP2N-04 转换/回写执行）
**Success Criteria** (what must be TRUE):
 1. 数据模型支持 `Record<string, string[]>`（或等价结构），一个源字段对应一个或多个目标字段
 2. 已有的 1:1 映射数据可平滑迁移到新结构，无需人工干预
 3. 管理后台字段映射 UI 支持"为某源字段动态添加/删除目标字段"，操作直观无需刷新整页
 4. 写回执行（webhook）与转换执行（step_executor）均能正确处理多目标字段，全部目标字段都被设置
 5. 完整的端到端验证：1 条 1:N 规则配置后，能在宜搭侧观察到多个字段被同时更新
**Plans:** 6 plans across 4 waves

Plans:
- [x] 09-01-PLAN.md -- Backend Pydantic schemas + field_mapping normalizer helper (Wave 1)
- [x] 09-02-PLAN.md -- Execution paths: transform.py / webhook_service / step_executor 1:N fan-out (Wave 2)
- [x] 09-03-PLAN.md -- Alembic migration: auto-wrap existing 1:1 data to 1:N (Wave 1, parallel with 09-01)
- [x] 09-04-PLAN.md -- Frontend WritebackRules List: sub-table rows UI (Wave 2, parallel with 09-02)
- [x] 09-05-PLAN.md -- Frontend Schemes/Steps.tsx: 1:N refactor (Wave 3, depends on 09-02 + 09-04)
- [x] 09-06-PLAN.md -- Integration tests + e2e verification (Wave 4, depends on all)