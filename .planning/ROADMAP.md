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
| 7. Configurable Kingdee API Paths | 0/6 | Ready to execute | — |
| 7. Configurable Kingdee API Paths | 0/6 | Planned | — |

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
- [ ] 07-01-PLAN.md -- Backend foundation: config KINGDEE_API_PREFIX + kingdee_service call_kingdee_api refactor
- [ ] 07-02-PLAN.md -- Database layer: Scheme model simplification, SchemeStep extension, Alembic migration
- [ ] 07-03-PLAN.md -- Execution pipeline: step_executor, webhook_service, transform use call_kingdee_api with target_api_path
- [ ] 07-04-PLAN.md -- Admin API + sync endpoint: scheme CRUD simplification, step field extension, sync endpoint cleanup
- [ ] 07-05-PLAN.md -- Frontend simplification: Create.tsx, List.tsx, Mappings.tsx redirect
- [ ] 07-06-PLAN.md -- Frontend step editor: Steps.tsx 4 new fields, API config section, validation
