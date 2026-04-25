# Phase 6: 宜搭表单组件定义查询与字段映射增强 - Context

**Gathered:** 2026-04-25
**Status:** Ready for planning

<domain>
## Phase Boundary

在已完成的中间件和管理后台（Phase 1-5）基础上，实现三个核心增强：

1. **组件定义获取与映射增强** — 通过宜搭OpenAPI查询表单组件定义，提升映射配置体验（从手动输入组件ID升级为自动发现、可视化配置），支持22种宜搭字段类型的自动转换。

2. **多步骤 API 链式配置** — 将现有单步方案扩展为多步骤链式流程，支持四种触发/目标组合（宜搭→金蝶、金蝶→宜搭、宜搭查询→金蝶、金蝶查询→宜搭），步骤间支持数据传递，每步可配置重试/超时。

3. **Webhook 反向流程** — 将金蝶Webhook回调作为触发步骤纳入链式体系，实现金蝶→中间件→宜搭的反向数据流。

4. **测试能力** — 支持单步测试和全流程测试，使用真实宜搭数据预览转换结果。

覆盖范围不包括：条件分支流程、多角色权限、其他ERP系统适配。
</domain>

<decisions>
## Implementation Decisions

### 组件定义获取与缓存
- **D-01:** 通过宜搭OpenAPI `GET /v1.0/yida/forms/{formUuid}/components` 获取表单组件定义（需确认具体参数和响应格式，先规划后调试）
- **D-02:** 按需获取 + 数据库缓存 — 用户在方案配置页点击"同步字段"按钮时调用API，结果存入Scheme表的JSON字段
- **D-03:** 组件定义缓存在Scheme表的 `form_components` JSON字段中（最小数据库变更），与方案配置绑定
- **D-04:** 增量合并策略 — 再次同步时比对新旧组件定义，保留已配置的映射关系，不直接删除字段，仅标记提醒"该字段在宜搭中已不存在"
- **D-05:** 自动识别子表单（tableField）组件 — 一次API调用返回主表单+子表单所有组件，无需单独查询子表单
- **D-06:** 前端展示字段类型图标 + 后端存储类型信息供转换逻辑使用
- **D-07:** API调用失败时阻止操作 — 确保组件定义数据完整可靠

### 映射界面增强
- **D-08:** 左侧全量展示宜搭字段（字段名+类型图标），右侧对应金蝶字段手动输入。未映射字段留空
- **D-09:** 主表单字段平铺展示，子表单字段作为可展开/收起的列表
- **D-10:** 不标注必填标识 — 用户根据业务需求自行判断哪些字段需要映射
- **D-11:** 常量字段保持现有方案配置中的管理方式，不纳入映射界面（宜搭中不存在对应字段）

### 金蝶字段定义目录
- **D-12:** 从已实现的代码中分析字段映射关系，生成金蝶采购订单字段种子数据
- **D-13:** 种子数据通过 Alembic 迁移脚本插入数据库（kingdee_field_catalog 表）
- **D-14:** 字段目录仅作参考辅助 — 映射界面提供下拉选择，但允许用户手动输入目录外的字段名
- **D-15:** 无独立管理界面 — 金蝶字段目录作为预置数据，不提供CRUD管理

### 类型感知的数据转换
- **D-16:** 利用字段类型信息实现自动类型转换 — 根据宜搭字段类型自动应用转换规则
- **D-17:** 类型转换注册表模式 — dict映射组件类型到转换函数，新增类型时只需添加一条规则
- **D-18:** 全量支持22种宜搭组件类型的转换规则（文本、数字、日期、金额、子表单、员工、部门、多选等）
- **D-19:** 复杂类型（员工→编号、部门→编号、多选→逗号连接、子表单→递归处理）在注册表中定义各自的转换策略
- **D-20:** 未识别类型降级为文本处理（直接传递原始值），不报错

### 多步骤 API 链式配置
- **D-21:** Scheme → Steps 数据模型 — 一个方案（Scheme）包含多个步骤（Step），保持方案为顶层概念
- **D-22:** 固定顺序链式调用，不支持条件分支
- **D-23:** 步骤间支持数据传递 — 上一步响应字段可引用到下一步的请求映射中（如第1步查询返回supplierId，第2步创建订单时使用）
- **D-24:** 每个步骤配置：触发类型、目标API路径、请求字段映射、响应字段提取、常量字段、重试次数、超时时间
- **D-25:** 支持四种触发/目标组合：宜搭触发→金蝶API、金蝶Webhook→宜搭、金蝶查询→宜搭、宜搭查询→金蝶
- **D-26:** 顺序执行 + 失败停止。每步可配置重试次数和超时时间（全局默认：重试3次、超时30秒）
- **D-27:** 宜搭回写作为特殊步骤类型 — 将金蝶返回的数据写回宜搭表单，是链式流程中的一个可配置步骤

### Webhook 反向流程
- **D-28:** Webhook 作为触发步骤纳入多步骤链式体系，不独立处理
- **D-29:** 金蝶推送Webhook触发中间件，中间件根据方案配置的映射规则转换数据并写入宜搭

### 测试能力
- **D-30:** 支持单步测试（测试某个步骤的转换结果）和全流程测试（执行完整链式调用）
- **D-31:** 测试使用真实宜搭数据，展示转换后的JSON结果供验证
- **D-32:** 独立预览端点 — `POST /admin/api/schemes/{id}/preview-mapping`

### 后端 API 设计
- **D-33:** 扩展现有 Scheme API — 在 `/admin/api/schemes/{id}/` 路径下新增组件定义和测试端点
- **D-34:** 新增端点包括：同步组件定义、获取组件列表、单步预览、全流程测试

### 数据库变更与向后兼容
- **D-35:** 最小变更 — Scheme表新增 `form_components` JSON字段；新建 `kingdee_field_catalog` 表；新建 `scheme_steps` 表
- **D-36:** 完全向后兼容 — 新字段设为可选（有默认值），已有单步方案自动迁移为包含一个步骤的多步骤方案
- **D-37:** 自动迁移现有方案 — 迁移时保留所有配置，前端和API对外兼容

### 前端设计
- **D-38:** 步骤链编辑器 — 可视化编辑步骤链（拖拽排序、添加/删除步骤、配置每步参数）
- **D-39:** 映射界面重构 — 左侧全量宜搭字段、右侧金蝶字段输入，支持同步字段按钮

### Claude's Discretion
- 宜搭组件定义API的具体参数和响应格式（需实际调试确认）
- 类型转换注册表的具体实现细节
- 步骤链编辑器的具体交互设计（拖拽方式、连接线样式等）
- 步骤间数据传递的引用语法（如 `${step1.supplierId}` 或其他）
- kingdee_field_catalog 表的具体字段定义
- scheme_steps 表的具体字段定义和关系
- 迁移脚本的具体实现
- 前端步骤链编辑器的组件选型

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 宜搭 API 文档
- `宜搭接口文档/批量获取表单实例数据.md` — YiDa batchGet API 参数和响应结构
- `宜搭接口文档/创建或更新表单数据格式说明.md` — 22种宜搭组件类型定义（textField、numberField、dateField、tableField等）
- `宜搭接口文档/HTTP连接器开发文档.md` — 宜搭连接器触发格式
- `宜搭接口文档/保存表单数据.md` — 宜搭表单写入API
- `宜搭接口文档/新增或更新表单实例.md` — 宜搭实例写入API
- 钉钉开放平台: `https://open.dingtalk.com/document/orgapp/dingtalk-yida-forms-formuuid-components` — 宜搭组件定义查询API（需浏览器访问确认具体格式）

### 金蝶 API 文档
- `金蝶接口文档/采购订单新增.md` — Kingdee采购订单API字段定义
- `金蝶接口文档/OpenAPI调用流程.md` — Kingdee API调用约定

### 现有代码（必须理解再改造）
- `app/services/transform.py` — 当前字段映射转换逻辑（build_kingdee_payload、类型转换）、硬编码映射字典
- `app/services/yida_service.py` — YiDa API调用模式（token管理、httpx异步）
- `app/services/kingdee_service.py` — Kingdee API调用逻辑
- `app/admin/schemes.py` — 方案CRUD API端点
- `app/db/models.py` — 数据库模型（Scheme表结构）
- `app/routers/api.py` — Sync端点、Webhook端点
- `app/routers/webhook.py` — Webhook路由（如有）
- `app/services/webhook_service.py` — Webhook处理逻辑（如有）
- `app/frontend/src/pages/Schemes/Mappings.tsx` — 当前映射配置界面
- `app/frontend/src/pages/Schemes/Create.tsx` — 方案创建页面

### 需求与架构
- `.planning/REQUIREMENTS.md` — 验收标准
- `.planning/PROJECT.md` — 项目约束、技术栈
- `.planning/phases/05-demo/05-CONTEXT.md` — Phase 5 数据库模型、方案管理、映射界面设计决策
- `.planning/phases/03-data-flow-engine/03-CONTEXT.md` — 数据流管道设计、字段映射原始方案

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `app/auth/dingtalk.py` — DingTalkTokenManager，组件定义API使用相同的token管理
- `app/services/yida_service.py` — fetch_form_instances()、update_form_instance() 等函数可直接复用，新增 fetch_form_components() 遵循相同模式
- `app/services/transform.py` — build_kingdee_payload() 核心转换逻辑可复用，需改造为接受步骤级映射参数
- `app/admin/schemes.py` — 方案CRUD API可直接扩展
- `app/db/models.py` — Scheme模型可直接扩展新字段
- `app/frontend/src/pages/Schemes/Mappings.tsx` — 映射界面可重构
- `alembic/` — 迁移框架已搭建

### Established Patterns
- Pydantic BaseSettings 统一配置
- FastAPI Depends 依赖注入
- APIRouter 路由分组 — /admin/api/ 前缀 + JWT验证
- SQLAlchemy 2.0 异步 ORM + Alembic 迁移
- httpx.AsyncClient 异步HTTP调用
- structlog JSON 日志
- React + Ant Design Pro 前端

### Integration Points
- `app/db/models.py` — 需扩展 Scheme 模型新增 form_components 字段，新建 scheme_steps 表
- `app/admin/schemes.py` — 需新增组件同步、预览、测试端点
- `app/services/transform.py` — 需改造为类型感知转换、步骤级映射
- `app/services/yida_service.py` — 需新增 fetch_form_components() 函数
- `app/routers/api.py` — sync 端点需支持多步骤执行
- `app/frontend/src/pages/Schemes/` — 映射界面重构、新增步骤链编辑器
- `alembic/versions/` — 新增迁移脚本

</code_context>

<specifics>
## Specific Ideas

- 宜搭组件定义API端点：`GET /v1.0/yida/forms/{formUuid}/components`（需确认具体参数格式）
- 步骤链编辑器参考"流程图式"交互：步骤节点+连接线，支持拖拽排序
- 步骤间数据传递语法建议：`${stepN.fieldName}` 引用上一步响应字段
- 现有代码中的硬编码映射字典（transform.py）应作为迁移参考，提取金蝶字段种子数据
- 宜搭22种组件类型在 `创建或更新表单数据格式说明.md` 中有完整定义
- Webhook已有初步实现文件（app/routers/webhook.py、app/services/webhook_service.py）

</specifics>

<deferred>
## Deferred Ideas

- 条件分支流程 — 多步骤链中根据响应条件选择不同分支。架构复杂度高，当前固定顺序足够
- 多ERP系统适配 — 扩展到旺店通、数据中台等系统。属于整体架构扩展
- 金蝶字段目录管理界面 — 当前仅预置种子数据，未来可增加CRUD管理
- 步骤并行执行 — 当前仅支持顺序执行，并行需要更复杂的编排逻辑

</deferred>

---

*Phase: 06-yida-component-mapping*
*Context gathered: 2026-04-25*
