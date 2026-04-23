# Requirements: 宜搭-金蝶中间件

**Defined:** 2026-04-20
**Core Value:** 宜搭通过HTTP连接器触发中间件，中间件自动完成"查询宜搭表单 → 数据归纳清洗 → 组装金蝶JSON → 提交采购订单"的端到端流程

## v1 Requirements

Requirements for initial release (Phase 1 Demo). Each maps to roadmap phases.

### Project Setup

- [ ] **SETUP-01**: FastAPI项目骨架搭建，包含模块目录结构（routers/services/auth/models/utils）
- [ ] **SETUP-02**: 配置管理模块，支持.env环境变量加载（API Key、AppKey/Secret、Host等）
- [ ] **SETUP-03**: 日志模块，记录请求/响应/耗时/异常信息

### Authentication

- [ ] **AUTH-01**: 金蝶access_token自动获取，通过app_id/app_secret调用getToken接口
- [ ] **AUTH-02**: Token内存缓存，有效期2小时（7200秒），提前10分钟自动刷新
- [ ] **AUTH-03**: 金蝶API返回401时自动刷新Token并重试（最多1次）
- [ ] **AUTH-04**: 宜搭入站请求API Key鉴权（Header: X-API-Key）
- [ ] **AUTH-05**: 钉钉access_token获取，用于调用宜搭OpenAPI

### Data Acquisition

- [ ] **DATA-01**: 中间件调用宜搭OpenAPI batchGet接口，根据formUuid + formInstanceIdList批量查询表单数据
- [ ] **DATA-02**: 解析宜搭返回的表单实例数据，提取业务字段（供应商编码、物料编码、数量等）

### Data Transformation

- [ ] **XFORM-01**: 宜搭表单字段映射为金蝶采购订单主表字段（org_number、supplier_number、billtype_number等）
- [ ] **XFORM-02**: 将多条宜搭明细行转换为金蝶billentry数组（material_number、qty、unit_number等）
- [ ] **XFORM-03**: 组装完整的金蝶采购订单请求体（data数组包含主表+billentry嵌套结构）

### Kingdee Integration

- [ ] **KING-01**: 调用金蝶采购订单新增接口（/kapi/v2/pm/pm_purorderbill/add）
- [ ] **KING-02**: 组装金蝶请求头（accesstoken、X-KDApi-AppID、x-acgw-identity、Content-Type）
- [ ] **KING-03**: 解析金蝶API响应，返回成功/失败状态及错误信息

### API Endpoint

- [ ] **API-01**: POST /api/purchase-order/sync 接口，接收formUuid和formInstanceIdList参数
- [ ] **API-02**: 请求参数Pydantic校验，返回清晰的422错误信息
- [ ] **API-03**: 返回JSON格式的同步结果（success/error/data字段）

### Deployment

- [ ] **DEPL-01**: Uvicorn ASGI服务配置
- [ ] **DEPL-02**: Systemd服务单元文件配置
- [x] **DEPL-03**: Nginx反向代理配置（HTTPS终结）

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Web Management

- **WEB-01**: Web管理界面，支持接口调度方案管理
- **WEB-02**: 可视化字段映射配置，无需硬编码
- **WEB-03**: 日志查看与搜索功能
- **WEB-04**: 异常展示与告警通知

### Advanced Features

- **ADV-01**: 多实例数据归纳分组（按供应商+组织+日期）
- **ADV-02**: 数据校验规则引擎
- **ADV-03**: 批量查询分页处理
- **ADV-04**: 幂等性支持（Idempotency-Key）

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| 消息队列 | Demo阶段请求量小，同步处理即可 |
| 数据库持久化 | 日志文件足够，Phase 2升级为入库 |
| 用户管理系统 | 中间件是系统间调用，不面向终端用户 |
| Docker容器化 | Demo阶段增加复杂度，云服务器直接部署更高效 |
| 多系统适配器 | Phase 3交付（旺店通、数据中台等） |
| 实时监控仪表板 | Phase 2交付 |
| OAuth2.0集成 | API Key鉴权足够满足Demo需求 |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| SETUP-01 | Phase 1: Project Foundation | Pending |
| SETUP-02 | Phase 1: Project Foundation | Pending |
| SETUP-03 | Phase 1: Project Foundation | Pending |
| AUTH-01 | Phase 2: Authentication Layer | Pending |
| AUTH-02 | Phase 2: Authentication Layer | Pending |
| AUTH-03 | Phase 2: Authentication Layer | Pending |
| AUTH-04 | Phase 2: Authentication Layer | Pending |
| AUTH-05 | Phase 2: Authentication Layer | Pending |
| DATA-01 | Phase 3: Data Flow Engine | Pending |
| DATA-02 | Phase 3: Data Flow Engine | Pending |
| XFORM-01 | Phase 3: Data Flow Engine | Pending |
| XFORM-02 | Phase 3: Data Flow Engine | Pending |
| XFORM-03 | Phase 3: Data Flow Engine | Pending |
| KING-01 | Phase 3: Data Flow Engine | Pending |
| KING-02 | Phase 3: Data Flow Engine | Pending |
| KING-03 | Phase 3: Data Flow Engine | Pending |
| API-01 | Phase 3: Data Flow Engine | Pending |
| API-02 | Phase 3: Data Flow Engine | Pending |
| API-03 | Phase 3: Data Flow Engine | Pending |
| DEPL-01 | Phase 4: Deployment & Verification | Pending |
| DEPL-02 | Phase 4: Deployment & Verification | Pending |
| DEPL-03 | Phase 4: Deployment & Verification | Complete |

**Coverage:**
- v1 requirements: 22 total
- Mapped to phases: 22
- Unmapped: 0

---
*Requirements defined: 2026-04-20*
*Last updated: 2026-04-20 after roadmap creation*
