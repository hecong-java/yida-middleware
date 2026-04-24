# Phase 5: Demo - Context

**Gathered:** 2026-04-24
**Status:** Ready for planning

<domain>
## Phase Boundary

基于已完成的 API 中间件（Phase 1-4），构建完整的后台管理系统。将硬编码的字段映射和配置变为可管理、可配置的方案体系，增加同步日志查询、异常告警、幂等性防重复提交能力，并提供 React 管理界面。覆盖 WEB-01（接口调度方案管理）、WEB-02（字段映射可视化配置）、WEB-03（日志查看与搜索）、WEB-04（异常展示与告警）、ADV-04（幂等性支持）。多实例归纳分组、数据校验规则引擎、批量查询分页延后至后续版本。

</domain>

<decisions>
## Implementation Decisions

### 技术栈与数据库
- **D-01:** 前端使用 React + Ant Design Pro — 企业级中后台标准方案，组件丰富，与钉钉宜搭企业场景契合
- **D-02:** 数据库使用 SQLite — 零配置嵌入式，Demo阶段单机部署最简单，未来升级 MySQL 只需改连接字符串
- **D-03:** ORM 使用 SQLAlchemy 2.0（异步模式）+ Alembic 管理迁移 — 与 FastAPI 配合最佳，支持 SQLite/MySQL/PostgreSQL

### 功能范围与优先级
- **D-04:** 核心功能全部纳入 Phase 5：接口调度方案管理（WEB-01）、字段映射可视化配置（WEB-02）、日志查看与搜索（WEB-03）、异常展示与告警（WEB-04）
- **D-05:** 高级功能仅纳入幂等性支持（ADV-04）— 基于 Idempotency-Key 防止重复提交
- **D-06:** 延后至后续版本：多实例归纳分组（ADV-01）、数据校验规则引擎（ADV-02）、批量查询分页（ADV-03）

### 认证与权限体系
- **D-07:** 管理后台使用 JWT Token 认证 — 区别于宜搭侧的 API Key，管理员通过用户名密码登录获取 token
- **D-08:** 简单管理员角色 — 登录后可操作所有功能，无多角色区分。未来可扩展为 RBAC
- **D-09:** 首次启动自动创建默认管理员账户（admin/admin），首次登录强制修改密码

### 字段映射配置化
- **D-10:** 字段映射存储在数据库中，通过管理后台 CRUD 操作 — 替代 transform.py 中的硬编码字典
- **D-11:** 表格形式配置界面 — 左列宜达字段 component ID、右列金蝶字段名，下拉选择或手动输入。简洁实用
- **D-12:** 修改映射后实时生效 — 无需重启服务，接口层每次从数据库加载映射

### 前后端部署架构
- **D-13:** React 构建产物由 FastAPI StaticFiles 中间件托管 — 单端口部署，CORS 天然无问题。Nginx 只需代理一个端口

### 调度方案数据模型
- **D-14:** 集中式方案模型 — 一个方案包含：基本信息（名称、描述）+ 宜达配置（appType, formUuid, systemToken, userId）+ 金蝶配置（API路径、常量字段）+ 字段映射（header映射 + entry映射 + 子表单组件ID）
- **D-15:** 宜达连接器请求体带方案标识（schemeId），中间件根据标识从数据库加载对应配置和映射

### 同步日志存储
- **D-16:** 同步记录存数据库 — 包含请求参数、金蝶响应、耗时、状态、错误信息、关联方案。管理后台直接查询展示
- **D-17:** 日志永久保留 — 不自动清理，支持长期回溯和审计

### 告警通知
- **D-18:** 通过钉钉自定义机器人 Webhook 发送告警消息 — 企业场景最自然，配置只需 Webhook URL + Secret
- **D-19:** 汇总告警策略 — 同一方案按时间窗口汇总失败事件，避免告警风暴。具体窗口大小由 Claude 决定

### Claude's Discretion
- React 项目目录结构（放 app/frontend/ 或独立仓库）
- Ant Design Pro 版本和具体组件选型
- SQLAlchemy 模型定义细节（表结构、索引、关系）
- Alembic 迁移脚本组织方式
- JWT token 有效期和刷新策略
- 数据库连接池配置
- 日志表字段粒度（是否分别存储请求体和响应体）
- 告警汇总窗口大小（如5分钟）
- 钉钉机器人消息格式和模板
- 前端路由结构和页面布局
- StaticFiles 挂载路径（如 /admin/）
- 幂等性去重的 key 生成策略和过期清理

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 现有代码（必须理解再改造）
- `app/services/transform.py` — 当前硬编码的字段映射字典（YIDA_TO_KINGDEE_HEADER_MAP、YIDA_TO_KINGDEE_ENTRY_MAP）、常量字段（_CONSTANT_FIELDS、_ENTRY_CONSTANT_FIELDS）、build_kingdee_payload() 逻辑。Phase 5 需将这些逻辑改为从数据库加载
- `app/routers/api.py` — 当前 sync 端点和 webhook 端点。Phase 5 需修改 sync 端点以支持 schemeId 参数和数据库配置加载
- `app/models/schemas.py` — 当前 Pydantic 模型。Phase 5 需扩展请求模型增加 schemeId
- `app/core/config.py` — 当前 Settings 配置。Phase 5 需增加数据库路径、JWT 密钥、钉钉 Webhook 等配置
- `app/services/yida_service.py` — YiDa batchGet 调用逻辑，需从方案配置中读取参数
- `app/services/kingdee_service.py` — Kingdee API 调用逻辑，需从方案配置中读取 API 路径和常量字段

### 需求规格
- `.planning/REQUIREMENTS.md` — WEB-01~04、ADV-04 验收标准
- `.planning/PROJECT.md` — 项目约束、技术栈限制

### 先前 Phase 上下文（模式参考）
- `.planning/phases/01-project-foundation/01-CONTEXT.md` — 目录结构约定、配置管理模式、日志设计
- `.planning/phases/03-data-flow-engine/03-CONTEXT.md` — 数据流管道设计、字段映射方案、错误处理策略
- `.planning/phases/04-deployment-verification/04-CONTEXT.md` — 部署架构（Uvicorn + Nginx）

### API 文档
- `宜搭接口文档/批量获取表单实例数据.md` — YiDa batchGet API 参数结构
- `宜搭接口文档/HTTP连接器开发文档.md` — 宜达连接器触发格式
- `金蝶接口文档/采购订单新增.md` — Kingdee 采购订单 API 字段定义
- `金蝶接口文档/OpenAPI调用流程.md` — Kingdee API 调用约定

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `app/auth/kingdee.py` — KingdeeTokenManager，token 生命周期管理可直接复用
- `app/auth/dingtalk.py` — DingTalkTokenManager，token 获取可直接复用
- `app/auth/api_key.py` — API Key 验证依赖，保护 /api/ 路由
- `app/core/logging.py` — structlog JSON 日志框架，可扩展日志写入数据库
- `app/main.py` — FastAPI 应用实例，可直接注册新路由和 StaticFiles
- `app/services/transform.py` — build_kingdee_payload() 的核心转换逻辑可复用，需改造为接受动态映射参数
- `app/services/yida_service.py` — fetch_form_instances() 和 writeback_kingdee_ids() 可复用
- `app/services/kingdee_service.py` — create_purchase_order() 和 query_purchase_order() 可复用

### Established Patterns
- Pydantic BaseSettings 统一配置 — D-04 统一 Settings 类
- FastAPI Depends 依赖注入 — API Key 验证、路由保护
- APIRouter 路由分组 — /api/ 前缀 + 依赖注入
- structlog.get_logger("app.module.submodule") — 模块级日志
- httpx.AsyncClient 异步 HTTP 调用
- 模块级单例模式（token managers）

### Integration Points
- `app/main.py` — 需注册管理后台路由（/admin/api/）、StaticFiles 中间件
- `app/routers/api.py` — sync 端点需增加 schemeId 参数，从数据库加载配置
- `app/services/transform.py` — 需改造为接受动态映射配置参数
- `app/core/config.py` — 需增加 DATABASE_URL、JWT_SECRET、DINGTALK_WEBHOOK_URL 等配置
- `pyproject.toml` — 需增加 sqlalchemy、alembic、python-jose、passlib 等依赖

</code_context>

<specifics>
## Specific Ideas

- 当前 transform.py 中 org_number="hnnl8888" 硬编码，管理后台应支持按方案配置
- 常量字段（billtype_number、biztype_number 等）也应作为方案配置的一部分，而非硬编码
- 宜达连接器需在请求体中增加 schemeId 字段，或通过 URL 路径传递
- 管理后台需提供仪表板首页，展示同步成功率、最近失败、活跃方案等概览

</specifics>

<deferred>
## Deferred Ideas

- 多实例归纳分组（ADV-01）— 按供应商+组织+日期跨批次合并采购订单。需引入异步任务队列，架构变动大
- 数据校验规则引擎（ADV-02）— 可配置的校验规则。当前基础必填校验足够
- 批量查询分页（ADV-03）— 宜达 batchGet 超过100条时分批查询。当前数据量未触发限制

</deferred>

---

*Phase: 05-demo*
*Context gathered: 2026-04-24*
