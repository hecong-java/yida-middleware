# Phase 7: Configurable Kingdee API Paths - Context

**Gathered:** 2026-04-28
**Status:** Ready for planning

<domain>
## Phase Boundary

将金蝶API相关配置从方案（Scheme）级别下沉到步骤（SchemeStep）级别，实现：
1. **API路径可配置** — `target_api_path` 在执行管道中实际生效，所有金蝶API调用从步骤配置读取路径
2. **配置下沉** — 移除 `scheme.kingdee_api_path`，将常量字段、映射、组织号等金蝶相关配置全部移到步骤级别
3. **kingdee_service 重构** — 统一为 `call_kingdee_api()` 通用函数，删除 `create_purchase_order` 和 `query_purchase_order` 封装
4. **自动回写移除** — 移除 api.py 中自动回写逻辑，回写改为链式步骤由用户显式配置
5. **前端更新** — 步骤编辑器扩展新字段编辑UI，方案创建页简化为仅宜搭配置

覆盖范围不包括：条件分支流程、金蝶字段目录管理界面、多ERP系统适配。

</domain>

<decisions>
## Implementation Decisions

### API 路径策略
- **D-01:** 完整路径存储 — `target_api_path` 存储含操作后缀的完整相对路径（如 `pm/pm_purorderbill/add-YIDA`），代码不做后缀拼接
- **D-02:** 步骤 `target_api_path` 为空时直接报错，不回退到 scheme 级别。错误信息包含步骤名和配置指引（如 "步骤 'xxx' 缺少 target_api_path 配置，请在方案管理中设置"）
- **D-03:** 查询操作也使用 `target_api_path`，所有金蝶API调用统一走配置路径，无硬编码
- **D-04:** Webhook 回调触发的金蝶查询也使用步骤配置的路径
- **D-05:** 同步成功后的回写查询也使用配置路径（作为链式步骤）
- **D-06:** 新建步骤时 `target_api_path` 默认为空字符串，不继承方案级路径
- **D-07:** 前端步骤编辑器中，当 target_type 涉及金蝶API调用时，`target_api_path` 标记为必填并验证非空

### 方案级别简化
- **D-08:** 移除 `scheme.kingdee_api_path` — DB列 + 前端显示/编辑 + API 端点全部移除
- **D-09:** 移除 `scheme.header_mapping`、`scheme.entry_mapping` — 统一使用 `step.field_mapping`
- **D-10:** 移除 `scheme.constant_fields`、`scheme.entry_constant_fields` — 移到步骤级别
- **D-11:** 移除 `scheme.entry_org_fields`、`scheme.org_number` — 移到步骤级别
- **D-12:** 保留 `scheme.subform_component_id` 和 `scheme.entry_id_yida_field`（宜搭侧配置）
- **D-13:** Scheme 模型最终保留：name, description, is_active, yida_app_type, yida_form_uuid, yida_system_token, yida_user_id, form_components, subform_component_id, entry_id_yida_field
- **D-14:** 方案列表页简化 — 移除 API 路径列，可展示步骤数量等信息
- **D-15:** 方案 API 只管宜搭配置，步骤 API 管金蝶配置
- **D-16:** 新建方案后不自动创建空步骤，用户手动添加步骤

### 步骤级别扩展
- **D-17:** `step.field_mapping` 统一存储所有映射（header + entry），由 `subform_component_id` 区分 entry 级别
- **D-18:** `step.constant_fields` 包含 org_number 等所有常量，org_number 不单独存列
- **D-19:** 新增 `step.entry_constant_fields` JSON 列 — 注入到每行 billentry 的常量字段
- **D-20:** 新增 `step.entry_org_fields` JSON 列 — 指定哪些 entry 字段需要复制 constant_fields 中 org_number 的值
- **D-21:** 新增 `step.extra_headers` JSON 列 — 在公共 headers 基础上补充/覆盖的步骤级 headers
- **D-22:** 新增 `step.http_method` 列（默认 POST）— 步骤可配置 HTTP 方法
- **D-23:** `subform_component_id` 和 `entry_id_yida_field` 同时保留在 scheme 和 step 上

### kingdee_service 重构
- **D-24:** 新增 `call_kingdee_api(api_path, payload, method="POST", extra_headers=None, timeout=30)` 通用函数，内置 401/token 过期重试逻辑
- **D-25:** 删除 `create_purchase_order`、`query_purchase_order`、`query_purchase_order_by_id` 函数，所有调用方改用 `call_kingdee_api`
- **D-26:** 删除 `KINGDEE_PURCHASE_ORDER_URL` 和 `KINGDEE_QUERY_URL` 全局常量，仅保留路径字符串作为注释/文档参考
- **D-27:** `call_kingdee_api` 接受相对路径，内部拼接 `{KINGDEE_HOST}{KINGDEE_API_PREFIX}{target_api_path}`（自动去除路径前导 `/`）
- **D-28:** `call_kingdee_api` 返回统一结构 `{success, data, error, status_code}`
- **D-29:** 所有 import 更新一次性完成（step_executor.py、api.py、webhook_service.py 等）

### URL 构造
- **D-30:** URL 前缀通过环境变量 `KINGDEE_API_PREFIX` 配置，默认值 `/kapi/v2/lyw8/`，支持环境变量覆盖
- **D-31:** 所有金蝶 API 统一使用 `{KINGDEE_HOST}{KINGDEE_API_PREFIX}{target_api_path}` 模式
- **D-32:** 后端仅对 `target_api_path` 做非空校验
- **D-33:** 日志记录完整 URL（含前缀拼接后的结果）
- **D-34:** 前端 `target_api_path` 纯手动输入，不提供预置路径目录，无 placeholder 示例

### Sync 端点简化
- **D-35:** 完全移除 api.py 中的自动回写逻辑（同步成功后查询金蝶并写回宜搭的整个 try/except 块）
- **D-36:** 回写操作作为链式步骤由用户显式配置
- **D-37:** 移除遗留单步路径（无步骤的方案直接报错）
- **D-38:** 超时时间保持步骤级配置（`timeout_seconds`），传给 `call_kingdee_api`

### 数据库迁移
- **D-39:** 单个 Alembic 迁移脚本完成所有变更：
  1. 删除 scheme_steps 表中所有自动迁移的空步骤
  2. 从 schemes 表删除：kingdee_api_path, header_mapping, entry_mapping, constant_fields, entry_constant_fields, entry_org_fields, org_number
  3. 在 scheme_steps 表新增：entry_constant_fields(JSON), entry_org_fields(JSON), extra_headers(JSON), http_method(String, default="POST")
- **D-40:** 不做数据回填，迁移后现有方案需手动重新配置步骤
- **D-41:** SyncLog 表不变

### 配置与部署
- **D-42:** 新增环境变量 `KINGDEE_API_PREFIX`（默认 `/kapi/v2/lyw8/`），更新 `.env.example` 和 `deploy/` 配置
- **D-43:** 无新 Python 依赖

### 测试端点
- **D-44:** Phase 6 的测试端点（preview-mapping, test-flow）也更新为使用 `call_kingdee_api` + `step.target_api_path`

### Claude's Discretion
- 前端步骤编辑器的具体布局（新增字段的 UI 排列）
- `call_kingdee_api` 的详细参数设计和错误处理
- `build_kingdee_payload()` 参数签名的具体重构方式
- 迁移脚本的具体实现
- extra_headers 的 Key-Value 编辑器组件选型
- 前端步骤编辑器中各新字段的展示时机（何时显示/隐藏）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 现有代码（必须理解再改造）
- `app/services/kingdee_service.py` — 当前硬编码的 KINGDEE_PURCHASE_ORDER_URL、KINGDEE_QUERY_URL，create_purchase_order、query_purchase_order 函数。需要重构为 call_kingdee_api
- `app/services/step_executor.py` — 当前不使用 target_api_path，需要改为从步骤读取路径并传给 call_kingdee_api
- `app/routers/api.py` — 当前 sync 端点的多步骤路径、遗留单步路径、自动回写逻辑。需要大幅简化
- `app/db/models.py` — Scheme 和 SchemeStep ORM 模型。Scheme 需删除多个字段，SchemeStep 需新增字段
- `app/admin/schemes.py` — 方案 CRUD API 和步骤 API。需要移除金蝶相关字段、新增步骤字段
- `app/services/transform.py` — build_kingdee_payload() 需要重构参数签名
- `app/frontend/src/pages/Schemes/Create.tsx` — 方案创建页。需要移除金蝶相关字段
- `app/frontend/src/pages/Schemes/Steps.tsx` — 步骤编辑器。需要扩展新字段编辑 UI
- `app/frontend/src/pages/Schemes/List.tsx` — 方案列表页。需要移除 API 路径列
- `app/frontend/src/pages/Schemes/Mappings.tsx` — 映射配置界面
- `app/core/config.py` — Settings 类。需要新增 KINGDEE_API_PREFIX
- `app/services/webhook_service.py` — Webhook 处理。需要更新为使用 call_kingdee_api

### 金蝶 API 文档
- `金蝶接口文档/采购订单新增.md` — 采购订单 API 字段定义和路径格式
- `金蝶接口文档/OpenAPI调用流程.md` — Kingdee API 调用约定、headers 格式

### 宜搭 API 文档
- `宜搭接口文档/批量获取表单实例数据.md` — YiDa batchGet API
- `宜搭接口文档/HTTP连接器开发文档.md` — 宜搭连接器触发格式

### 先前 Phase 上下文
- `.planning/phases/06-/06-CONTEXT.md` — Phase 6 多步骤链式配置、步骤模型设计决策（D-21 到 D-39）
- `.planning/phases/05-demo/05-CONTEXT.md` — Phase 5 数据库模型、方案管理设计决策
- `.planning/phases/03-data-flow-engine/03-CONTEXT.md` — 数据流管道设计

### 部署配置
- `.env.example` — 需新增 KINGDEE_API_PREFIX
- `deploy/nginx.conf` — 部署配置参考
- `deploy/yida-kingdee.service` — Systemd 服务配置

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `app/services/kingdee_service.py:_build_headers()` — 公共 headers 构建逻辑可保留，由 call_kingdee_api 复用
- `app/services/kingdee_service.py:_is_token_expired_error()` — token 过期检测逻辑，call_kingdee_api 内置
- `app/services/step_executor.py:execute_step_chain()` — 链式执行框架可直接扩展
- `app/services/step_executor.py:execute_single_step()` — 单步执行逻辑需更新为传 api_path 给 call_kingdee_api
- `app/auth/kingdee.py` — KingdeeTokenManager token 管理可直接复用
- `app/db/models.py:SchemeStep` — 步骤模型已存在，需新增字段
- `alembic/` — 迁移框架已搭建

### Established Patterns
- Pydantic BaseSettings 统一配置 — 新增 KINGDEE_API_PREFIX
- FastAPI Depends 依赖注入
- APIRouter 路由分组 — /admin/api/ 前缀 + JWT验证
- SQLAlchemy 2.0 异步 ORM + Alembic 迁移
- httpx.AsyncClient 异步 HTTP 调用
- structlog JSON 日志
- React + Ant Design Pro 前端

### Integration Points
- `app/services/kingdee_service.py` — 核心重构点：新增 call_kingdee_api，删除旧函数
- `app/services/step_executor.py` — 更新 execute_single_step 使用 target_api_path
- `app/routers/api.py` — 简化 sync 端点，移除自动回写和遗留路径
- `app/db/models.py` — Scheme 删字段，SchemeStep 加字段
- `app/admin/schemes.py` — 方案 API 移除金蝶字段，步骤 API 加新字段
- `app/services/transform.py` — build_kingdee_payload 参数重构
- `app/frontend/src/pages/Schemes/` — 方案创建简化、步骤编辑器扩展
- `app/core/config.py` — 新增 KINGDEE_API_PREFIX
- `alembic/versions/` — 新增迁移脚本

</code_context>

<specifics>
## Specific Ideas

- 当前 kingdee_service.py 中 `KINGDEE_PURCHASE_ORDER_URL = f"{settings.KINGDEE_HOST}/kapi/v2/lyw8/pm/pm_purorderbill/add-YIDA"` 展示了完整的 URL 构造模式
- Phase 6 自动迁移创建的步骤字段全为空，迁移时直接删除这些空步骤
- 步骤编辑器需要新增的字段：entry_constant_fields (JSON), entry_org_fields (JSON), extra_headers (Key-Value), http_method (下拉), target_api_path (必填验证)
- 方案创建页面从当前的"一站式"变为只配置宜搭信息，金蝶配置完全在步骤编辑器中完成

</specifics>

<deferred>
## Deferred Ideas

- 金蝶 API 路径预置目录 — 前端提供常用金蝶 API 路径的下拉选择。属于前端体验优化
- 数据自动回填 — 迁移时将 scheme 级配置自动回填到步骤中。用户选择手动配置
- 条件分支流程 — 多步骤链中根据响应条件选择不同分支。架构复杂度高
- 多ERP系统适配 — 扩展到其他系统。属于整体架构扩展
- 步骤并行执行 — 当前仅支持顺序执行

</deferred>

---

*Phase: 07-configurable-kingdee-api-paths*
*Context gathered: 2026-04-28*
