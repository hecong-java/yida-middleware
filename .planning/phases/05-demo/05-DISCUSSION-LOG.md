# Phase 5: Demo - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-24
**Phase:** 05-demo
**Areas discussed:** 技术栈与数据库, 功能范围与优先级, 认证与权限体系, 字段映射配置化, 前后端部署架构, 调度方案数据模型, 同步日志存储设计, 告警通知渠道

---

## 技术栈与数据库

### 前端技术

| Option | Description | Selected |
|--------|-------------|----------|
| React + Ant Design Pro | 企业级中后台标准方案，组件丰富 | ✓ |
| Vue3 + Element Plus | 国内开发者熟悉度高，上手快 | |
| Streamlit | Python内置UI，无需前端构建链 | |
| 无前端（仅API） | 纯API后台，无界面 | |

**User's choice:** React + Ant Design Pro
**Notes:** 与钉钉宜搭企业场景契合，生态成熟

### 数据库

| Option | Description | Selected |
|--------|-------------|----------|
| SQLite | 零配置嵌入式，Demo阶段最简单 | ✓ |
| MySQL | 企业级，金蝶环境通常已有实例 | |
| PostgreSQL | 功能最强大，JSON支持好 | |

**User's choice:** SQLite

### ORM

| Option | Description | Selected |
|--------|-------------|----------|
| SQLAlchemy 2.0 + Alembic | 异步ORM，与FastAPI配合最佳 | ✓ |
| Tortoise ORM | 轻量异步，API简洁 | |
| 原生SQL | 灵活但维护成本高 | |

**User's choice:** SQLAlchemy 2.0 + Alembic

---

## 功能范围与优先级

### 核心功能

| Option | Description | Selected |
|--------|-------------|----------|
| 接口调度方案管理 (WEB-01) | 配置同步方案替代硬编码 | ✓ |
| 字段映射可视化配置 (WEB-02) | 表格形式配置映射关系 | ✓ |
| 日志查看与搜索 (WEB-03) | 按状态/日期/方案筛选 | ✓ |
| 异常展示与告警 (WEB-04) | 失败展示+钉钉告警 | ✓ |

**User's choice:** 全部纳入

### 高级功能

| Option | Description | Selected |
|--------|-------------|----------|
| 幂等性支持 (ADV-04) | Idempotency-Key防重复 | ✓ |
| 多实例归纳分组 (ADV-01) | 跨批次合并采购订单 | |
| 数据校验规则引擎 (ADV-02) | 可配置校验规则 | |
| 批量查询分页 (ADV-03) | 超过100条分批查询 | |

**User's choice:** 仅幂等性支持。其余延后。用户要求增加 ADV-04 时特别说明了需求。

---

## 认证与权限体系

### 管理后台认证方式

| Option | Description | Selected |
|--------|-------------|----------|
| JWT Token | 管理员登录获取token，FastAPI生态成熟 | ✓ |
| 钉钉OAuth登录 | 扫码授权，企业场景贴合但复杂度高 | |
| Session + Cookie | 传统方案，API后台略显笨重 | |
| 无认证（仅内网） | 依赖网络隔离 | |

**User's choice:** JWT Token

### 权限模型

| Option | Description | Selected |
|--------|-------------|----------|
| 简单管理员 | 单一角色，全功能操作 | ✓ |
| 双角色（管理员+只读） | 管理员可配置，只读可查看 | |
| 完整RBAC | 角色权限体系，Demo过重 | |

**User's choice:** 简单管理员

### 首个账户创建

| Option | Description | Selected |
|--------|-------------|----------|
| 默认账户 + 改密 | 首次启动创建admin/admin，强制改密 | ✓ |
| 环境变量/CLI初始化 | 通过配置或命令行创建 | |
| 首次注册自动管理员 | 注册页面创建第一个管理员 | |

**User's choice:** 默认账户 + 首次登录强制改密

---

## 字段映射配置化

### 映射存储位置

| Option | Description | Selected |
|--------|-------------|----------|
| 数据库存储 | CRUD操作，运行时加载，无需重启 | ✓ |
| 配置文件（YAML/JSON） | 简单但并发写入和热加载需额外处理 | |
| 数据库 + 内存缓存 | 兼顾热加载和性能 | |

**User's choice:** 数据库存储

### 配置界面设计

| Option | Description | Selected |
|--------|-------------|----------|
| 表格配置 | 左列宜达字段、右列金蝶字段，下拉/输入 | ✓ |
| 拖拽连线可视化 | 最直观但开发复杂 | |
| JSON编辑器 | 最灵活但不友好 | |

**User's choice:** 表格配置

### 热加载

| Option | Description | Selected |
|--------|-------------|----------|
| 实时生效 | 保存后立即生效 | ✓ |
| 重启生效 | 需要重启服务 | |

**User's choice:** 实时生效

---

## 前后端部署架构

### 部署方式

| Option | Description | Selected |
|--------|-------------|----------|
| 后端托管前端 | FastAPI StaticFiles托管React构建产物 | ✓ |
| Nginx分别托管 | 前后端独立部署 | |
| 前端CDN + 后端API | 适合大规模公网场景 | |

**User's choice:** 后端托管前端，单端口部署

---

## 调度方案数据模型

### 模型组织

| Option | Description | Selected |
|--------|-------------|----------|
| 集中式方案 | 一个方案包含所有配置 | ✓ |
| 拆分式（可复用子配置） | 子实体可复用但模型复杂 | |

**User's choice:** 集中式方案

### 方案标识方式

| Option | Description | Selected |
|--------|-------------|----------|
| 请求体带方案标识 | schemeId参数，路由清晰 | ✓ |
| 自动匹配formUuid | 不需修改连接器但可能冲突 | |
| 独立URL路由 | 每个方案一个URL | |

**User's choice:** 请求体带 schemeId

---

## 同步日志存储

### 存储方式

| Option | Description | Selected |
|--------|-------------|----------|
| 数据库存储 | 直接查询展示，与幂等性集成 | ✓ |
| 文件存储（解析展示） | 查询性能差 | |
| 混合（数据库 + 文件） | 主记录数据库，详情文件 | |

**User's choice:** 数据库存储

### 保留策略

| Option | Description | Selected |
|--------|-------------|----------|
| 保留30天 | 自动清理 | |
| 保留90天 | 长期回溯 | |
| 永久保留 | 手动管理 | ✓ |

**User's choice:** 永久保留

---

## 告警通知

### 告警渠道

| Option | Description | Selected |
|--------|-------------|----------|
| 钉钉机器人 Webhook | 企业场景最自然，配置简单 | ✓ |
| 邮件通知 | 通用但需SMTP服务器 | |
| 钉钉 + 邮件双渠道 | 覆盖全但工作量大 | |

**User's choice:** 钉钉机器人 Webhook

### 告警触发策略

| Option | Description | Selected |
|--------|-------------|----------|
| 每次失败立即告警 | 简单直接 | |
| 汇总告警（频率控制） | 按时间窗口汇总避免风暴 | ✓ |
| 可配置策略 | 灵活但复杂 | |

**User's choice:** 汇总告警（频率控制）

---

## Claude's Discretion

- React 项目目录结构
- Ant Design Pro 版本和组件选型
- SQLAlchemy 模型定义细节
- JWT token 有效期和刷新策略
- 告警汇总窗口大小
- 钉钉机器人消息格式
- 前端路由结构和页面布局
- StaticFiles 挂载路径
- 幂等性 key 生成策略

## Deferred Ideas

- 多实例归纳分组（ADV-01）
- 数据校验规则引擎（ADV-02）
- 批量查询分页（ADV-03）
