# Architecture Research: 宜搭-金蝶中间件

**Researched:** 2026-04-20
**Domain:** 宜搭-YiDa ↔ 金蝶云星空 数据同步中间件

## System Overview

```
┌─────────────┐         ┌──────────────────────────────────┐         ┌──────────────┐
│   宜搭平台   │◄──────►│         中间件服务                 │◄──────►│  金蝶云星空   │
│  (YiDa)     │  Webhook │                                  │ WebAPI  │  (Kingdee)   │
└─────────────┘         │  ┌─────────┐   ┌──────────────┐  │         └──────────────┘
                        │  │ API     │   │  Sync Engine │  │
                        │  │ Gateway │──►│  (Core)      │  │
                        │  └─────────┘   └──────┬───────┘  │
                        │                       │          │
                        │  ┌─────────┐   ┌──────▼───────┐  │
                        │  │ Field   │   │  Task Queue  │  │
                        │  │ Mapping │   │  (Celery)    │  │
                        │  │ Engine  │   └──────┬───────┘  │
                        │  └─────────┘          │          │
                        │  ┌─────────┐   ┌──────▼───────┐  │
                        │  │ Admin   │   │  PostgreSQL  │  │
                        │  │ Dashboard│  │  (State DB)  │  │
                        │  └─────────┘   └──────────────┘  │
                        └──────────────────────────────────┘
```

## Component Breakdown

### 1. API Gateway Layer
**Responsibility:** 接收外部请求，路由到对应处理器

- **宜搭回调接收器**: 接收宜搭表单提交/修改事件Webhook
- **金蝶状态监听**: 定时轮询或接收金蝶单据状态变更通知
- **管理后台API**: 提供RESTful API给前端管理界面
- **认证中间件**: 验证宜搭回调签名、管理后台JWT认证

**边界:** 只处理HTTP请求/响应，不包含业务逻辑

### 2. Sync Engine (Core)
**Responsibility:** 核心同步逻辑编排

- **Sync Orchestrator**: 编排同步流程（接收事件→字段映射→调用目标API→记录结果）
- **Push Sync (宜搭→金蝶)**: 将宜搭数据转换为金蝶格式并推送
- **Pull Sync (金蝶→宜搭)**: 将金蝶状态/数据回写宜搭
- **Idempotency Handler**: 保证幂等性（基于唯一业务键去重）

**边界:** 调用Field Mapping Engine进行数据转换，通过Task Queue异步执行

### 3. Field Mapping Engine
**Responsibility:** 字段映射和数据转换

- **Mapping Config Store**: 存储字段映射配置（PostgreSQL JSONB）
- **Type Converter**: 数据类型转换（日期、数字、枚举值）
- **Custom Function Runner**: 执行自定义转换函数
- **Mapping Validator**: 配置时验证映射有效性

**边界:** 纯数据处理，不关心数据来源和去向

### 4. Task Queue (Celery + Redis)
**Responsibility:** 异步任务执行和可靠性保障

- **Task Worker**: 执行同步任务
- **Retry Handler**: 失败重试（指数退避策略）
- **Dead Letter Queue**: 多次重试失败的任务归档
- **Scheduled Tasks**: 定时轮询金蝶状态变更、Token刷新

**边界:** 任务调度和执行，具体业务逻辑在Sync Engine

### 5. Database (PostgreSQL)
**Responsibility:** 持久化存储

核心数据表：
- `sync_records` — 同步记录（源ID、目标ID、状态、时间戳、重试次数）
- `field_mappings` — 字段映射配置（源字段、目标字段、转换规则）
- `sync_logs` — 同步日志（详细日志，用于排查问题）
- `system_config` — 系统配置（加密存储的API密钥等）
- `notification_rules` — 通知规则（什么条件触发什么通知）

**边界:** 数据存储层，通过SQLAlchemy ORM访问

### 6. Admin Dashboard (Vue 3 / React)
**Responsibility:** 管理界面

- **仪表盘**: 同步概览（成功率、今日量、趋势图）
- **同步记录管理**: 查看、搜索、筛选、手动重试
- **字段映射配置**: 可视化映射编辑器
- **系统设置**: API连接配置、通知设置
- **日志查看**: 详细的同步日志

**边界:** 纯前端，通过API Gateway与后端交互

## Data Flow

### 宜搭→金蝶 (采购订单推送)

```
1. 宜搭表单提交 → 宜搭推送Webhook到中间件
2. API Gateway 接收Webhook → 验证签名 → 创建同步任务
3. Celery Worker 取出任务
4. Sync Engine 从宜搭API拉取完整表单数据
5. Field Mapping Engine 根据映射配置转换数据
6. Sync Engine 调用金蝶WebAPI保存采购订单
7. 记录同步结果到 sync_records + sync_logs
8. 失败则进入重试队列
```

### 金蝶→宜搭 (状态回传)

```
1. Celery Beat 定时轮询金蝶单据状态
   或 金蝶事件回调触发
2. Sync Engine 获取金蝶单据最新状态
3. Field Mapping Engine 转换状态值
4. Sync Engine 调用宜搭API更新表单字段
5. 记录同步结果
6. 失败则进入重试队列
```

## Build Order (Dependencies)

```
Phase 1: Foundation
├── PostgreSQL schema + SQLAlchemy models
├── FastAPI application skeleton
├── Configuration management (pydantic-settings)
└── Docker development environment

Phase 2: Platform Connectors
├── 金蝶WebAPI client (认证 + CRUD)
├── 宜搭API client (认证 + 数据查询 + 回调接收)
└── 连接测试接口

Phase 3: Core Sync Engine
├── Field Mapping Engine
├── Sync Orchestrator (宜搭→金蝶)
├── Celery task definitions
└── Idempotency handling

Phase 4: Error Handling & Reliability
├── Retry mechanism (tenacity + Celery)
├── Dead letter queue
├── Sync state tracking
└── Notification (钉钉Webhook)

Phase 5: Admin Dashboard
├── Backend APIs (同步记录、配置管理)
├── Frontend framework setup
├── 仪表盘 + 同步记录管理
├── 字段映射可视化配置
└── 手动重试 + 手动触发同步

Phase 6: Bidirectional Sync
├── 金蝶→宜搭状态回写
├── Celery Beat 定时轮询
├── 后续业务数据同步
└── 双向同步闭环测试
```
