# Phase 8: 宜搭表单回写规则模块 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-27
**Phase:** 08-yida-writeback-rules
**Areas discussed:** Webhook 触发设计, 字段映射格式, 数据模型范围, 管理界面布局

---

## Webhook 触发设计

| Option | Description | Selected |
|--------|-------------|----------|
| 仅审批通过 | 只处理审批通过（agree）事件。最简单，符合 ROADMAP 描述 | ✓ |
| 通过 + 拒绝 | 支持审批通过和审批拒绝，分别配置不同规则 | |
| 全部流程事件 | 支持通过、拒绝、撤回、终止等多种事件，更灵活但复杂度更高 | |

**User's choice:** 仅审批通过
**Notes:** 最简单，符合 ROADMAP 描述

---

| Option | Description | Selected |
|--------|-------------|----------|
| 载荷含完整信息 | 宜搭审批回调自带 formUuid 和 formInstanceId，中间件可直接定位表单实例进行更新。无需额外查询步骤。 | ✓ |
| 需查询 formInstanceId | 回调仅含 processInstanceId，中间件需先调用宜搭 API 查询对应的 formInstanceId，再执行更新 | |
| 待研究 | 不确定宜搭审批回调的具体载荷格式，需要研究宜搭文档确认 | |

**User's choice:** 载荷含完整信息
**Notes:** 中间件可直接定位表单实例进行更新，无需额外查询步骤

---

| Option | Description | Selected |
|--------|-------------|----------|
| 独立 token 路径 | 每个规则有唯一 token，如 /api/yida-writeback/webhook/{token}。优点：规则间完全隔离，审计粒度最细。缺点：token 管理成本稍高。 | ✓ |
| 共用端点 + 规则匹配 | 所有规则共用 /api/yida-writeback/webhook，规则匹配靠 payload 中的表单 UUID 或规则名。优点：URL 简单。缺点：匹配失败时排查困难。 | |

**User's choice:** 独立 token 路径
**Notes:** 规则间完全隔离，审计粒度最细

---

| Option | Description | Selected |
|--------|-------------|----------|
| 随机 UUID | 生成随机 UUID v4 作为 token，存储在数据库 rules 表中。中间件收到请求后查库验证 token 并找到对应规则。 | ✓ |
| 用户自定 token | 用户手动输入一个随机字符串作为 token（如 32 位随机字符），存储在 DB 中。优点：用户可自定义。缺点：用户可能输入弱 token。 | |

**User's choice:** 随机 UUID
**Notes:** 自动生成，存储在数据库 rules 表中

---

## 字段映射格式

| Option | Description | Selected |
|--------|-------------|----------|
| 仅固定值 | JSON 字段映射：{"fieldId": "固定值"}。简单直观，适合固定值配置。 | ✓ |
| 固定值 + 动态引用 | 支持固定值 + 动态引用（如 ${payload.fieldName}），但会显著增加复杂度。ROADMAP 明确说简单映射。 | |
| 仅动态引用 | 全部是动态引用，不支持固定值。从回调载荷中提取字段值写入。 | |

**User's choice:** 仅固定值
**Notes:** 简单映射规则，只支持固定值

---

| Option | Description | Selected |
|--------|-------------|----------|
| 仅主表字段 | 只支持主表字段写入。简单，适合审批通过场景。 | ✓ |
| 主表 + 子表单 | 支持主表 + 子表单字段写入。需要处理子表单行的识别问题（一条还是多条），复杂度更高。 | |

**User's choice:** 仅主表字段
**Notes:** 简单，适合审批通过场景

---

## 数据模型范围

| Option | Description | Selected |
|--------|-------------|----------|
| 独立 WritebackRule 表 | 新建独立 WritebackRule 表，不与 Scheme/SchemeStep 表关联。规则自行存储 yida_form_uuid、yida_app_type 等配置。优点：完全独立，职责清晰。 | ✓ |
| 链接到 Scheme 表 | WritebackRule 链接到现有 Scheme，复用 scheme.yida_form_uuid 等配置。需要考虑一个 scheme 对应多个规则的情况。 | |

**User's choice:** 独立 WritebackRule 表
**Notes:** 完全独立，职责清晰

---

| Option | Description | Selected |
|--------|-------------|----------|
| 逻辑删除 | WritebackRule 表新增 is_active (启用状态) 字段，默认 True。禁用规则时逻辑删除，不物理删除记录。 | ✓ |
| 物理删除 | 直接物理删除数据库记录。不保留历史。 | |

**User's choice:** 逻辑删除
**Notes:** 禁用规则时不物理删除记录

---

| Option | Description | Selected |
|--------|-------------|----------|
| 新建 WritebackLog 表 | 新建 WritebackLog 表，存储规则 ID、表单实例 ID、更新字段、API 响应、触发时间。优点：独立审计，不与其他日志混淆。 | ✓ |
| 复用 SyncLog | 复用现有 SyncLog 表，增加 type 或 source 字段区分。优点：统一日志表，减少表数量。缺点：日志类型混杂。 | |

**User's choice:** 新建 WritebackLog 表
**Notes:** 独立审计，不与其他日志混淆

---

| Option | Description | Selected |
|--------|-------------|----------|
| 不支持子表单 | WritebackRule 表结构简单，不支持子表单写入。只有主表字段映射。 | ✓ |
| 支持子表单 | WritebackRule 表新增 subform_component_id 和 subform_mapping_json 列，支持子表单写入。复杂度稍高。 | |

**User's choice:** 不支持子表单
**Notes:** 表结构简单，不支持子表单写入

---

## 管理界面布局

| Option | Description | Selected |
|--------|-------------|----------|
| 独立一级菜单 | 后台左侧菜单新增独立一级菜单"回写规则"。优点：与方案管理平级，职责清晰。缺点：多一个顶级菜单项。 | ✓ |
| 方案管理子菜单 | 回写规则作为方案管理下的二级菜单（如 方案管理 > 回写规则）。优点：层级更少。缺点：概念混杂（回写规则≠步骤）。 | |

**User's choice:** 独立一级菜单
**Notes:** 与方案管理平级，职责清晰

---

| Option | Description | Selected |
|--------|-------------|----------|
| 列表 + 弹窗编辑 | 页面包含规则列表 + 新建/编辑弹窗。用户在列表页点击新建，弹窗内完成所有配置。 | ✓ |
| 单独编辑页 | 单独的新建/编辑页面。页面内完成所有配置，然后返回列表。 | |

**User's choice:** 列表 + 弹窗编辑
**Notes:** 弹窗内完成所有配置

---

| Option | Description | Selected |
|--------|-------------|----------|
| 左右双栏映射 | 左右两栏布局，左侧可选宜搭字段，右侧输入固定值。参考 Phase 6 的 Mappings 页面风格。 | ✓ |
| 键值对列表 | 键值对列表，每行一个字段：输入框绑定的宜搭字段名 + 输入框填入的固定值。简单直观。 | |
| 表格形式 | 表格形式，每行：字段标识 + 固定值。紧凑但可读性稍差。 | |

**User's choice:** 左右双栏映射
**Notes:** 参考 Phase 6 的 Mappings 页面风格

---

## Claude's Discretion

以下领域由 Claude 在规划/实现时自行决定：
- 左右双栏映射的具体组件实现（参考 Mappings.tsx 的字段选择器）
- 弹窗编辑的具体表单字段布局
- 列表页的分页、搜索、排序功能
- 日志查看界面的展示格式
- 错误处理的具体策略

## Deferred Ideas

- 子表单字段写入 — 未来扩展，需考虑子表单行识别问题
- 多事件类型支持（拒绝、撤回、终止）— 属于功能扩展
- 动态引用映射（${payload.fieldName}）— 属于功能扩展
- 回写规则与 Scheme 关联 — 概念混杂，暂不考虑

---

*Phase: 08-yida-writeback-rules*
*Discussion log generated: 2026-05-27*