# Phase 8: 宜搭表单回写规则模块 - Context

**Gathered:** 2026-05-27
**Status:** Ready for planning

<domain>
## Phase Boundary

实现独立于现有方案/步骤系统的"回写规则"配置模块。宜搭流程表单审批通过后通过 webhook 回调中间件，中间件按预设的简单映射规则调用宜搭 API 修改本表单记录的指定字段。

覆盖范围：
- 新建 WritebackRule 数据表（独立于 Scheme/SchemeStep）
- Webhook 触发端点 `/api/yida-writeback/webhook/{token}`
- 字段映射配置（仅固定值，仅主表）
- 管理界面（独立菜单 + 列表 + 弹窗编辑）
- WritebackLog 审计日志

覆盖范围不包括：子表单写入、条件分支、多事件类型。
</domain>

<decisions>
## Implementation Decisions

### Webhook 触发设计
- **D-01:** 仅支持审批通过（agree）事件。不支持拒绝、撤回、终止等其他事件
- **D-02:** 回调载荷含完整信息：宜搭审批回调自带 formUuid 和 formInstanceId，中间件无需额外查询即可直接定位表单实例进行更新
- **D-03:** Webhook 端点使用独立 token 路径：`/api/yida-writeback/webhook/{token}`，每个规则有唯一 token，规则间完全隔离
- **D-04:** Webhook token 使用随机 UUID v4 自动生成，存储在数据库 rules 表中

### 字段映射格式
- **D-05:** 仅支持固定值映射：`{"fieldId": "固定值"}`。不支持动态引用（如 ${payload.fieldName}），符合 ROADMAP 的"简单映射规则"描述
- **D-06:** 仅支持主表字段写入。不支持子表单字段写入。WritebackRule 表结构中不包含 subform 相关字段

### 数据模型范围
- **D-07:** 新建独立 WritebackRule 表，不与 Scheme/SchemeStep 表关联。规则自行存储 yida_app_type、yida_form_uuid、yida_system_token 等宜搭配置
- **D-08:** 规则删除采用逻辑删除（is_active=False），禁用规则时不物理删除记录
- **D-09:** 新建独立 WritebackLog 表存储审计日志，不复用 SyncLog 表。WritebackLog 存储：规则 ID、表单实例 ID、更新字段、API 响应、触发时间

### 管理界面布局
- **D-10:** 管理入口为独立一级菜单"回写规则"，与方案管理平级
- **D-11:** 规则编辑采用列表页 + 弹窗编辑模式（Modal）。用户在列表页点击新建/编辑，弹窗内完成所有配置
- **D-12:** 字段映射配置界面采用左右双栏布局：左侧可选宜搭字段，右侧输入固定值。参考 Phase 6 的 Mappings 页面风格

### WritebackRule 表结构（概要）
- `id`: 主键
- `name`: 规则名称
- `yida_app_type`: 宜搭应用类型
- `yida_form_uuid`: 目标表单 UUID
- `yida_system_token`: 宜搭系统 Token
- `yida_user_id`: 宜搭用户 ID
- `webhook_token`: UUID v4，用于 /api/yida-writeback/webhook/{token} 路径
- `field_mapping_json`: JSON，格式 `{"fieldId": "固定值", ...}`，仅主表字段
- `is_active`: Boolean，默认 True，逻辑删除标识
- `created_at`, `updated_at`: 时间戳

### WritebackLog 表结构（概要）
- `id`: 主键
- `rule_id`: 外键关联 WritebackRule
- `form_instance_id`: 宜搭表单实例 ID
- `updated_fields`: JSON，更新的字段列表
- `api_response`: JSON，宜搭 API 响应内容
- `status`: String，成功/失败状态
- `triggered_at`: 时间戳

### 执行流程
1. 宜搭审批通过 → POST `/api/yida-writeback/webhook/{token}`
2. 中间件根据 token 查库找到对应 WritebackRule
3. 从 payload 提取 formInstanceId
4. 解析 field_mapping_json，构造 formData 更新请求
5. 调用 yida_service.update_form_instance() 更新表单
6. 写入 WritebackLog 审计记录
7. 返回成功/失败响应

### Claude's Discretion
- 左右双栏映射的具体组件实现（参考 Mappings.tsx 的字段选择器）
- 弹窗编辑的具体表单字段布局
- 列表页的分页、搜索、排序功能
- 日志查看界面的展示格式
- 错误处理的具体策略

</decisions>

<specifics>
## Specific Ideas

- "审批通过后触发，最简单，符合 ROADMAP 描述"
- "载荷含完整信息，中间件可直接定位表单实例进行更新，无需额外查询步骤"
- "简单映射规则，只支持固定值"
- "独立菜单，与方案管理平级，职责清晰"
- "左右双栏映射，参考 Phase 6 的 Mappings 页面风格"

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 现有代码（必须理解再改造）
- `app/services/yida_service.py` — `update_form_instance()` 函数，用于更新宜搭表单字段
- `app/services/yida_service.py` — `fetch_form_components()` 函数，用于获取宜搭表单组件定义（字段选择需要）
- `app/routers/` — 现有 webhook 路由模式参考
- `app/admin/schemes.py` — Admin CRUD 模式参考
- `app/db/models.py` — 现有 ORM 模型模式参考
- `app/frontend/src/pages/Schemes/Mappings.tsx` — 左右双栏映射界面参考

### 宜搭 API 文档
- `宜搭接口文档/` — 审批回调格式、更新 API 调用方式

### 先前 Phase 上下文
- `.planning/phases/06-/06-CONTEXT.md` — Phase 6 的字段映射 UI 决策和宜搭组件发现逻辑
- `.planning/phases/07-configurable-kingdee-api-paths/07-CONTEXT.md` — Phase 7 的数据模型和 CRUD 模式

</canonical_refs>

<codebase_context>
## Existing Code Insights

### Reusable Assets
- `yida_service.update_form_instance()` — 直接可用于回写操作
- `yida_service.fetch_form_components()` — 用于字段选择器（获取宜搭字段列表）
- `app/admin/schemes.py` — Admin CRUD 模式可复用，参考其 Pydantic + SQLAlchemy 异步模式

### Established Patterns
- Pydantic BaseModel 用于请求/响应校验
- SQLAlchemy 2.0 异步 ORM 模型
- FastAPI APIRouter 路由分组 + JWT 验证
- React + Ant Design 前端
- 左右双栏字段映射（Mappings.tsx 已实现）

### Integration Points
- `app/services/yida_service.py` — 新增 webhook 触发入口调用 update_form_instance
- `app/routers/` — 新增 `/api/yida-writeback/webhook/{token}` 端点
- `app/db/models.py` — 新增 WritebackRule 和 WritebackLog ORM 模型
- `alembic/versions/` — 新增迁移脚本

</codebase_context>

<deferred>
## Deferred Ideas

- 子表单字段写入 — 未来扩展，需考虑子表单行识别问题
- 多事件类型支持（拒绝、撤回、终止）— 属于功能扩展
- 动态引用映射（${payload.fieldName}）— 属于功能扩展
- 回写规则与 Scheme 关联 — 概念混杂，暂不考虑

---

*Phase: 08-yida-writeback-rules*
*Context gathered: 2026-05-27*