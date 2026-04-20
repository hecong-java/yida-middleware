# Stack Research: 宜搭-金蝶中间件

**Researched:** 2026-04-20
**Domain:** Enterprise Integration Middleware (YiDa ↔ Kingdee K3 Cloud)

## Recommended Stack

### Backend Framework

| Component | Choice | Version | Rationale | Confidence |
|-----------|--------|---------|-----------|------------|
| Web Framework | FastAPI | 0.115+ | 异步支持、自动OpenAPI文档、Pydantic数据校验、类型提示强 | High |
| HTTP Client | httpx | 0.28+ | 支持async、与FastAPI配合最佳、连接池管理 | High |
| Data Validation | Pydantic v2 | 2.10+ | FastAPI内置、自动校验请求/响应结构、序列化高效 | High |
| Env Config | python-dotenv | 1.0+ | .env文件管理敏感配置（API Key、Secret） | High |

### Logging & Monitoring

| Component | Choice | Version | Rationale | Confidence |
|-----------|--------|---------|-----------|------------|
| Logging | Python logging + structlog | 24.0+ | 结构化日志输出，Phase 2升级为入库存储 | Medium |
| ASGI Server | Uvicorn | 0.34+ | 高性能ASGI服务器，生产环境稳定 | High |

### Deployment

| Component | Choice | Version | Rationale | Confidence |
|-----------|--------|---------|-----------|------------|
| Process Manager | Systemd | — | Linux标准服务管理，简单可靠 | High |
| Reverse Proxy | Nginx | 1.24+ | HTTPS终结、负载均衡、静态文件服务 | High |
| Python | CPython | 3.10+ | 类型提示完善、match语法、性能提升 | High |

### What NOT to Use

| Rejected | Why |
|----------|-----|
| Flask | 不原生支持async，API文档需额外库 |
| requests | 不支持异步，会阻塞FastAPI事件循环 |
| Django | 全功能框架过重，中间件场景不需要ORM/模板等 |
| Celery | Demo阶段无需任务队列，同步调用即可 |
| Docker | Demo阶段增加复杂度，云服务器直接部署更高效 |

## Dependency Summary

```
fastapi>=0.115.0
uvicorn[standard]>=0.34.0
httpx>=0.28.0
pydantic>=2.10.0
python-dotenv>=1.0.0
structlog>=24.0.0
```
