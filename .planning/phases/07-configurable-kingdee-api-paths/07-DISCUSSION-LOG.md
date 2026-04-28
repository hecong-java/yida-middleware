# Phase 7: Configurable Kingdee API Paths - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-28
**Phase:** 07-configurable-kingdee-api-paths
**Areas discussed:** API Path 回退链优先级, kingdee_service 重构方式, URL构造与业务对象

---

## API Path 回退链优先级

| Option | Description | Selected |
|--------|-------------|----------|
| 单路径 + 自动后缀 | 一个路径字段，创建/查询后缀由代码自动拼接 | |
| 拆分为两个字段 | 创建路径和查询路径分开存储 | |
| 完整路径存储 | 路径含完整后缀，代码直接使用 | ✓ |

**User's choice:** 完整路径存储

---

| Option | Description | Selected |
|--------|-------------|----------|
| step → scheme → 默认值 | 三级回退链 | |
| step → 报错 | 空时直接报错提示用户配置 | ✓ |
| 只用 scheme 级别 | 不支持步骤级配置 | |

**User's choice:** step → 报错

---

| Option | Description | Selected |
|--------|-------------|----------|
| 自动回填 | 迁移时用 scheme 值填入 step | |
| 手动配置 | 现有方案需手动配置 | ✓ |

**User's choice:** 手动配置

---

| Option | Description | Selected |
|--------|-------------|----------|
| 都更新 | 遗留路径和多步骤路径都更新 | ✓ |
| 只更新多步骤路径 | 遗留路径保持硬编码 | |

**User's choice:** 都更新

---

| Option | Description | Selected |
|--------|-------------|----------|
| 查询也用 target_api_path | 查询操作也使用步骤配置路径 | ✓ |
| 查询保持硬编码 | 查询用固定 URL | |

**User's choice:** 查询也用 target_api_path

---

| Option | Description | Selected |
|--------|-------------|----------|
| 继承方案路径 | 新建步骤默认继承 scheme 路径 | |
| 保持空字符串 | 每次都需手动填写 | ✓ |

**User's choice:** 保持空字符串

---

| Option | Description | Selected |
|--------|-------------|----------|
| Webhook也用配置路径 | Webhook 回调也使用步骤配置 | ✓ |
| Webhook保持不变 | Webhook 逻辑不改 | |

**User's choice:** Webhook也用配置路径

---

| Option | Description | Selected |
|--------|-------------|----------|
| 回写也配置 | 同步后回写查询也走配置路径 | ✓ |
| 回写用默认路径 | 回写用硬编码路径 | |

**User's choice:** 回写也配置

---

| Option | Description | Selected |
|--------|-------------|----------|
| 明确错误信息 | 含步骤名和配置指引 | ✓ |
| 由你决定 | Claude 决定错误信息格式 | |

**User's choice:** 明确错误信息

---

| Option | Description | Selected |
|--------|-------------|----------|
| 前端必填验证 | target_api_path 标记必填 | ✓ |
| 仅后端报错 | 前端不强制 | |

**User's choice:** 前端必填验证

---

| Option | Description | Selected |
|--------|-------------|----------|
| 移除 scheme 级字段 | 彻底删除 kingdee_api_path | ✓ |
| 保留给遗留路径使用 | scheme 级字段继续用于遗留路径 | |

**User's choice:** 移除 scheme 级字段

---

| Option | Description | Selected |
|--------|-------------|----------|
| 遗留路径也要求有步骤 | 无步骤则报错 | ✓ |
| 保留作为过渡 | scheme 级字段作为遗留路径来源 | |

**User's choice:** 遗留路径也要求有步骤

---

| Option | Description | Selected |
|--------|-------------|----------|
| DB+前端一起移除 | Alembic 迁移 + 前端移除 | ✓ |
| 仅前端移除 | DB 保留列不使用 | |

**User's choice:** DB+前端一起移除

---

| Option | Description | Selected |
|--------|-------------|----------|
| 常量字段保留在 scheme | 常量不移动 | |
| 常量也移到步骤级别 | entry_constant_fields, entry_org_fields, org_number 全移 | ✓ |

**User's choice:** 常量也移到步骤级别

**Notes:** 范围扩展较大，用户确认一起做

---

| Option | Description | Selected |
|--------|-------------|----------|
| 本 phase 仅做 API 路径 | 常量移动延后到独立 phase | |
| 一起做 | 全部在 Phase 7 完成 | ✓ |

**User's choice:** 一起做

---

| Option | Description | Selected |
|--------|-------------|----------|
| 映射也移到步骤 | header_mapping, entry_mapping 合入 step.field_mapping | ✓ |
| 映射保留在 scheme | 两套映射共存 | |

**User's choice:** 映射也移到步骤

---

| Option | Description | Selected |
|--------|-------------|----------|
| 方案管宜搭，步骤管金蝶 | 清晰职责分离 | ✓ |
| 保持两套共存 | 不改 API 结构 | |

**User's choice:** 方案管宜搭，步骤管金蝶

---

| Option | Description | Selected |
|--------|-------------|----------|
| 统一映射 | field_mapping 统一存储，subform_component_id 区分 | ✓ |
| 分开存储 | step 新增 header_mapping 和 entry_mapping | |

**User's choice:** 统一映射

---

| Option | Description | Selected |
|--------|-------------|----------|
| 回写作为步骤 | 显式配置回写步骤 | ✓ |
| 回写保持自动触发 | 自动回写但用步骤路径 | |

**User's choice:** 回写作为步骤

---

| Option | Description | Selected |
|--------|-------------|----------|
| 不回填，手动配置 | 迁移后手动重新配置 | ✓ |
| 自动回填步骤 | 迁移时自动填入 | |

**User's choice:** 不回填，手动配置

---

| Option | Description | Selected |
|--------|-------------|----------|
| 保留宜达相关字段 | subform_component_id, entry_id_yida_field 留在 scheme | ✓ |
| 全部移到步骤 | 所有配置移到步骤 | |

**User's choice:** 保留宜达相关字段

---

| Option | Description | Selected |
|--------|-------------|----------|
| 方案列表简化 | 移除 API 路径列，展示步骤数量 | ✓ |
| 保持展示 API 路径 | 从步骤读取显示 | |

**User's choice:** 方案列表简化

---

| Option | Description | Selected |
|--------|-------------|----------|
| SyncLog 不变 | 保持现有结构 | ✓ |
| SyncLog 记录配置快照 | 新增字段记录 API 路径 | |

**User's choice:** SyncLog 不变

---

| Option | Description | Selected |
|--------|-------------|----------|
| 自动创建空步骤 | 保存方案时自动创建默认步骤 | |
| 手动添加步骤 | 不自动创建 | ✓ |

**User's choice:** 手动添加步骤

---

| Option | Description | Selected |
|--------|-------------|----------|
| 重构参数签名 | build_kingdee_payload 接受步骤级参数 | ✓ |
| 保持不变 | 在外层组装参数 | |

**User's choice:** 重构参数签名

---

| Option | Description | Selected |
|--------|-------------|----------|
| 删除空步骤 | 迁移时清除 Phase 6 自动创建的空步骤 | ✓ |
| 现有步骤保留但清空 | 步骤保留但字段为空 | |

**User's choice:** 删除空步骤

---

| Option | Description | Selected |
|--------|-------------|----------|
| 一次性完成 | 单个 Alembic 迁移脚本 | ✓ |
| 分步迁移 | 多个迁移脚本 | |

**User's choice:** 一次性完成

---

## kingdee_service 重构方式

| Option | Description | Selected |
|--------|-------------|----------|
| 通用函数 + 封装 | 新增 call_kingdee_api，保留旧函数加参数 | ✓ |
| 加参数不改名 | 直接给旧函数加 api_path 参数 | |
| 统一为单一函数 | 删除所有具体函数 | |

**User's choice:** 通用函数 + 封装

---

| Option | Description | Selected |
|--------|-------------|----------|
| 相对路径 + 前缀拼接 | 用户填相对路径，代码拼接前缀 | ✓ |
| 完整 URL | 用户填完整地址 | |

**User's choice:** 相对路径 + 前缀拼接

---

| Option | Description | Selected |
|--------|-------------|----------|
| 环境变量 | KINGDEE_API_PREFIX 环境变量 | ✓ |
| 代码常量 | 硬编码不可配置 | |

**User's choice:** 环境变量

---

| Option | Description | Selected |
|--------|-------------|----------|
| 删除硬编码常量 | 删除全局 URL 常量 | ✓ |
| 保留为默认值 | 保留作为回退 | |

**User's choice:** 删除硬编码常量

---

| Option | Description | Selected |
|--------|-------------|----------|
| 删除 query 封装 | query 函数全部删除，用 call_kingdee_api | ✓ |
| 加 api_path 参数 | 保留 query 函数加参数 | |

**User's choice:** 删除 query 封装

---

| Option | Description | Selected |
|--------|-------------|----------|
| 也删除 | create_purchase_order 也删除 | ✓ |
| 保留封装 | 保留作为语义封装 | |

**User's choice:** 也删除

---

| Option | Description | Selected |
|--------|-------------|----------|
| 统一返回结构 | {success, data, error, status_code} | ✓ |
| 原始 response | 返回原始 response | |

**User's choice:** 统一返回结构

---

| Option | Description | Selected |
|--------|-------------|----------|
| 一次性更新 | 所有 import 一次改完 | ✓ |
| 保留别名逐步迁移 | 旧函数作为别名 | |

**User's choice:** 一次性更新

---

| Option | Description | Selected |
|--------|-------------|----------|
| 内置重试 | call_kingdee_api 内部处理重试 | ✓ |
| 重试在调用方 | 重试逻辑移到调用方 | |

**User's choice:** 内置重试

---

| Option | Description | Selected |
|--------|-------------|----------|
| 测试端点也更新 | preview-mapping, test-flow 也更新 | ✓ |
| 测试端点不动 | 保持旧函数 | |

**User's choice:** 测试端点也更新

---

## URL构造与业务对象

| Option | Description | Selected |
|--------|-------------|----------|
| 统一前缀模式 | 所有金蝶 API 用相同前缀模式 | ✓ |
| 多种模式支持 | 不同业务对象不同前缀 | |

**User's choice:** 统一前缀模式

---

| Option | Description | Selected |
|--------|-------------|----------|
| 提供路径目录 + 手动输入 | 预置常用路径下拉选择 | |
| 纯手动输入 | 无预置路径 | ✓ |

**User's choice:** 纯手动输入

---

| Option | Description | Selected |
|--------|-------------|----------|
| 提供 placeholder 示例 | 输入框展示示例路径 | |
| 无提示 | 纯文本输入 | ✓ |

**User's choice:** 无提示

---

| Option | Description | Selected |
|--------|-------------|----------|
| 基本非空校验 | 仅校验非空和非法字符 | ✓ |
| 不校验 | 直接传给金蝶 | |
| 格式校验 | 校验 URL 格式规则 | |

**User's choice:** 基本非空校验

---

| Option | Description | Selected |
|--------|-------------|----------|
| 自动去除前导 / | 拼接时处理双斜杠 | ✓ |
| 不处理 | 用户需确保格式 | |

**User's choice:** 自动去除前导 /

---

| Option | Description | Selected |
|--------|-------------|----------|
| 记录完整 URL | 日志含前缀拼接结果 | ✓ |
| 只记录相对路径 | 仅记用户填写的路径 | |

**User's choice:** 记录完整 URL

---

| Option | Description | Selected |
|--------|-------------|----------|
| Headers 可配置 | 步骤级 extra_headers | ✓ |
| Headers 不变 | 固定 headers | |

**User's choice:** Headers 可配置

---

| Option | Description | Selected |
|--------|-------------|----------|
| extra_headers 列 | 在公共 headers 基础上补充/覆盖 | ✓ |
| 完全自定义 | 步骤完全自定义所有 headers | |

**User's choice:** extra_headers 列

---

| Option | Description | Selected |
|--------|-------------|----------|
| Key-Value 编辑器 | 前端 key-value 交互 | ✓ |
| JSON 文本框 | 直接写 JSON | |

**User's choice:** Key-Value 编辑器

---

| Option | Description | Selected |
|--------|-------------|----------|
| 固定 POST | 所有金蝶调用用 POST | |
| 可配置方法 | 步骤可选 POST/GET 等 | ✓ |

**User's choice:** 可配置方法

---

| Option | Description | Selected |
|--------|-------------|----------|
| 新增 http_method 列 | 独立列，默认 POST | ✓ |
| 不单独存储 | 放在其他字段 | |

**User's choice:** 新增 http_method 列

---

| Option | Description | Selected |
|--------|-------------|----------|
| 保持步骤级超时 | 从 timeout_seconds 读取 | ✓ |
| 固定超时 | call_kingdee_api 内固定 | |

**User's choice:** 保持步骤级超时

---

| Option | Description | Selected |
|--------|-------------|----------|
| 默认值 + 环境变量覆盖 | 默认 /kapi/v2/lyw8/ | ✓ |
| 必填环境变量 | 必须配置 | |

**User's choice:** 默认值 + 环境变量覆盖

---

| Option | Description | Selected |
|--------|-------------|----------|
| 合并到 constant_fields | org_number 作为常量字段 | ✓ |
| 单独列存储 | 新增 step.org_number | |

**User's choice:** 合并到 constant_fields

---

| Option | Description | Selected |
|--------|-------------|----------|
| 保留 entry_org_fields 配置 | 步骤级配置保留 | ✓ |
| 移除，用户手动配置 | 用户直接配 entry_constant_fields | |

**User's choice:** 保留 entry_org_fields 配置

---

| Option | Description | Selected |
|--------|-------------|----------|
| 独立列 | entry_constant_fields 独立 JSON 列 | ✓ |
| 合并存储 | 合并到 constant_fields | |

**User's choice:** 独立列

---

| Option | Description | Selected |
|--------|-------------|----------|
| 仅作文档参考 | 保留路径字符串作为注释 | ✓ |
| 完全删除 | 不保留任何引用 | |

**User's choice:** 仅作文档参考

---

| Option | Description | Selected |
|--------|-------------|----------|
| 更新 .env.example | 新增 KINGDEE_API_PREFIX | ✓ |
| 不更新 | 默认值在代码中 | |

**User's choice:** 更新 .env.example

---

| Option | Description | Selected |
|--------|-------------|----------|
| 需要更新 | deploy/ 配置新增环境变量 | ✓ |
| 不需要更新 | 仅应用层变更 | |

**User's choice:** 需要更新

---

| Option | Description | Selected |
|--------|-------------|----------|
| 完全移除自动回写 | api.py 移除回写块 | ✓ |
| 保留但可选 | 保留自动回写作为可选 | |

**User's choice:** 完全移除自动回写

---

| Option | Description | Selected |
|--------|-------------|----------|
| Claude 决定布局 | 步骤编辑器布局由 Claude 决定 | ✓ |
| 最小改动 | 仅加必填验证 | |

**User's choice:** Claude 决定布局

---

| Option | Description | Selected |
|--------|-------------|----------|
| 无新依赖 | 不新增 Python 依赖 | ✓ |
| 新增依赖 | 新增其他依赖 | |

**User's choice:** 无新依赖

---

## Claude's Discretion

- 前端步骤编辑器的具体布局和组件选型
- call_kingdee_api 的详细参数设计
- build_kingdee_payload() 参数签名重构细节
- Alembic 迁移脚本具体实现
- extra_headers Key-Value 编辑器组件
- 各新字段在步骤编辑器中的展示时机

## Deferred Ideas

- 金蝶 API 路径预置目录 — 前端提供常用路径下拉选择
- 数据自动回填 — 迁移时自动将 scheme 配置填入步骤
- 条件分支流程 — 多步骤链中条件选择
- 多ERP系统适配 — 扩展到其他 ERP
- 步骤并行执行
