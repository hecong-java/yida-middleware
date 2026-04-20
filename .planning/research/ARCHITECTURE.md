# Architecture Research: 宜搭-金蝶中间件

**Researched:** 2026-04-20
**Domain:** Enterprise Integration Middleware

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    FastAPI Application                    │
│                                                          │
│  ┌──────────────┐    ┌──────────────┐    ┌────────────┐ │
│  │   Router      │    │   Service    │    │    Auth    │ │
│  │              │    │   Layer      │    │   Layer    │ │
│  │ purchase.py  │───▶│              │───▶│            │ │
│  │              │    │ yida_svc     │    │ token_mgr  │ │
│  │              │    │ kingdee_svc  │    │            │ │
│  │              │    │ transform    │    │            │ │
│  └──────────────┘    └──────────────┘    └────────────┘ │
│         │                   │                   │        │
│         ▼                   ▼                   ▼        │
│  ┌──────────────┐    ┌──────────────┐    ┌────────────┐ │
│  │   Models     │    │   Config     │    │   Logger   │ │
│  │ schemas.py   │    │ config.py    │    │ logger.py  │ │
│  └──────────────┘    └──────────────┘    └────────────┘ │
└─────────────────────────────────────────────────────────┘
         │
         ▼
   External APIs:
   - 钉钉宜搭OpenAPI (gettoken + batchGet)
   - 金蝶K3 Cloud API (oauth2/token + purorderbill/add)
```

## Component Boundaries

| Component | Responsibility | Inbound | Outbound |
|-----------|---------------|---------|----------|
| **Router** | HTTP路由、请求校验、响应格式化 | 宜搭HTTP触发 | Service Layer |
| **yida_service** | 宜搭数据采集 | Service调用 | 钉钉OpenAPI |
| **kingdee_service** | 金蝶接口调用 | Service调用 | 金蝶K3 Cloud API |
| **transform** | 数据清洗与格式转换 | Service调用 | 无（纯计算） |
| **token_manager** | Token生命周期管理 | kingdee_service调用 | 金蝶Token API |
| **config** | 配置管理 | 所有模块读取 | .env文件 |
| **logger** | 日志记录 | 所有模块调用 | 日志文件 |

## Data Flow

```
宜搭 HTTP POST
     │
     ▼
Router (purchase.py)
  │ 校验API Key
  │ 解析 formUuid + formInstanceIdList
     │
     ▼
yida_service.batch_get_form_data()
  │ 获取钉钉access_token
  │ 调用batchGet API
  │ 返回表单实例列表
     │
     ▼
transform.build_purchase_order()
  │ 字段映射（宜搭 → 金蝶）
  │ 组装billentry数组
  │ 返回金蝶请求体
     │
     ▼
kingdee_service.create_purchase_order()
  │ 获取金蝶access_token
  │ POST金蝶API
  │ 处理401重试
  │ 返回结果
     │
     ▼
Logger记录请求/响应
     │
     ▼
返回JSON响应给宜搭
```

## Suggested Build Order

1. **Config + Logger** — 基础设施，无外部依赖
2. **Token Manager** — 金蝶Token管理，独立模块
3. **YiDa Service** — 宜搭数据采集，依赖Config
4. **Transform** — 数据转换引擎，依赖YiDa数据结构
5. **Kingdee Service** — 金蝶接口调用，依赖Token Manager + Transform
6. **Router** — 主路由串联，依赖所有Service

## Key Design Decisions

- **分层架构**: Router → Service → External API，职责清晰
- **同步处理**: Demo阶段使用async/await但不引入消息队列
- **Token单例**: TokenManager全局单例，内存缓存
- **无数据库**: 日志写文件，Phase 2升级为入库
