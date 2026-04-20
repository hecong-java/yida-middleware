# Stack Research: 宜搭-金蝶中间件

**Researched:** 2026-04-20
**Domain:** 宜搭-YiDa ↔ 金蝶云星空 数据同步中间件

## Recommended Stack

### Core Framework

| Component | Choice | Version | Confidence | Rationale |
|-----------|--------|---------|------------|-----------|
| Web Framework | **FastAPI** | 0.115+ | High | 异步原生，高性能，自动OpenAPI文档，适合API密集型中间件 |
| ASGI Server | **Uvicorn** | 0.34+ | High | FastAPI标准搭配，生产稳定 |
| Python | **3.11+** | 3.11/3.12 | High | 性能提升显著，类型提示更完善 |

### Database & ORM

| Component | Choice | Version | Confidence | Rationale |
|-----------|--------|---------|------------|-----------|
| Database | **PostgreSQL** | 16+ | High | 可靠的关系型数据库，JSONB支持灵活字段映射存储 |
| ORM | **SQLAlchemy 2.0** | 2.0+ | High | 异步支持好，成熟稳定，Python生态标准 |
| Migration | **Alembic** | 1.13+ | High | SQLAlchemy标准迁移工具 |

### Task Queue & Message

| Component | Choice | Version | Confidence | Rationale |
|-----------|--------|---------|------------|-----------|
| Task Queue | **Celery + Redis** | Celery 5.4+ | Medium | 成熟的异步任务队列，支持重试、定时任务、死信队列 |
| Message Broker | **Redis** | 7.2+ | High | 同时作为Celery broker和缓存，部署简单 |
| Scheduler | **Celery Beat** | (内置于Celery) | Medium | 定时检查金蝶状态变更，补充事件驱动 |

### HTTP Client

| Component | Choice | Version | Confidence | Rationale |
|-----------|--------|---------|------------|-----------|
| HTTP Client | **httpx** | 0.27+ | High | 异步原生，连接池管理，超时控制，替代requests |
| Retry | **tenacity** | 8.3+ | High | 灵活的重试策略，支持指数退避 |

### Admin Dashboard

| Component | Choice | Version | Confidence | Rationale |
|-----------|--------|---------|------------|-----------|
| Admin UI | **Vue 3 + Element Plus** | Vue 3.4+, EP 2.7+ | Medium | 中文生态好，后台组件丰富，适合管理界面 |
| OR | **React + Ant Design** | React 18+, AntD 5+ | Medium | 同样成熟的方案，看团队偏好 |
| API Docs | **FastAPI Swagger** | (内置) | High | 自动生成，无需额外维护 |

### Monitoring & Logging

| Component | Choice | Version | Confidence | Rationale |
|-----------|--------|---------|------------|-----------|
| Logging | **structlog** | 24.1+ | High | 结构化日志，便于检索和分析 |
| Notification | **钉钉机器人 Webhook** | N/A | High | 用户已在钉钉生态，通知无缝集成 |

### Configuration

| Component | Choice | Version | Confidence | Rationale |
|-----------|--------|---------|------------|-----------|
| Config | **pydantic-settings** | 2.3+ | High | 类型安全的环境变量和配置管理 |
| Env | **python-dotenv** | 1.0+ | High | 开发环境配置 |

### Testing

| Component | Choice | Version | Confidence | Rationale |
|-----------|--------|---------|------------|-----------|
| Test Framework | **pytest** | 8.2+ | High | Python标准测试框架 |
| Async Test | **pytest-asyncio** | 0.23+ | High | FastAPI异步测试必需 |
| HTTP Mock | **respx** / **responses** | Latest | High | Mock金蝶和宜搭API |

## What NOT to Use

| Avoid | Why |
|-------|-----|
| **Flask** | 不原生支持异步，API密集场景性能不足 |
| **Django** | 过重，中间件不需要Django的ORM/模板/Admin等全栈功能 |
| **RabbitMQ** | 对于小规模场景（<500单/天）过于复杂，Redis足够 |
| **Kafka** | 同上，不适合小规模场景 |
| **MongoDB** | 需要事务支持保证数据一致性，PostgreSQL更适合 |
| **requests** | 同步阻塞，不适合异步架构，用httpx替代 |

## Deployment

| Component | Choice | Confidence | Rationale |
|-----------|--------|------------|-----------|
| Container | **Docker** | High | 标准化部署，环境一致 |
| Process Manager | **Docker Compose** | High | 小规模场景，编排FastAPI + Celery + Redis + PostgreSQL |
| Reverse Proxy | **Nginx** | High | SSL终止，静态文件服务，负载均衡 |
| SSL | **Let's Encrypt** | High | 免费SSL证书 |

## 金蝶云星空 API 接入

- **协议**: HTTPS POST，JSON格式
- **认证**: 通过 `/K3Cloud/Kingdee.BOS.WebApi.ServicesStub.AuthService.ValidateUser.common.kdsvc` 获取Cookie/Token
- **采购订单保存**: `/K3Cloud/Kingdee.BOS.WebApi.ServicesStub.DynamicFormService.Save.common.kdsvc`
- **采购订单查询**: `/K3Cloud/Kingdee.BOS.WebApi.ServicesStub.DynamicFormService.ExecuteBillQuery.common.kdsvc`
- **注意**: 需要处理登录会话过期，建议每次请求前验证Cookie有效性

## 宜搭开放平台 API 接入

- **协议**: HTTPS，阿里云API网关
- **认证**: AppKey + AppSecret，通过OAuth 2.0获取Access Token
- **表单数据查询**: 宜搭开放平台提供表单实例查询API
- **事件回调**: 宜搭支持表单提交/修改/删除的事件回调（Webhook）
- **注意**: 宜搭回调需要验证签名，需实现回调URL供宜搭推送事件
