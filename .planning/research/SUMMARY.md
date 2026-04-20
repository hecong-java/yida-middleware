# Research Summary: 宜搭-金蝶中间件

**Synthesized:** 2026-04-20

## Stack Recommendation

- **后端**: Python 3.11+ / FastAPI / SQLAlchemy 2.0 / Celery + Redis
- **数据库**: PostgreSQL 16+ (JSONB用于灵活字段映射存储)
- **前端**: Vue 3 + Element Plus 或 React + Ant Design
- **部署**: Docker Compose (FastAPI + Celery Worker + Redis + PostgreSQL + Nginx)
- **HTTP客户端**: httpx (异步) + tenacity (重试)
- **日志**: structlog (结构化日志)
- **通知**: 钉钉机器人Webhook

**避免使用**: Flask(无异步), Django(过重), RabbitMQ/Kafka(小规模不需要), MongoDB(需要事务)

## Table Stakes Features

必须有的功能，缺少任何一个用户都无法正常使用：

1. **采购订单完整同步** — 头信息 + 明细行原子提交到金蝶
2. **字段映射配置** — 可配置的宜搭↔金蝶字段对应关系
3. **自动重试机制** — 网络失败/API限流后自动指数退避重试
4. **同步日志记录** — 每条同步记录的状态、时间、详情
5. **幂等性保证** — 重复提交不产生重复数据
6. **金蝶会话自动刷新** — Cookie过期自动重新登录
7. **HTTPS + 凭证加密** — 安全传输和存储

## Differentiating Features

提升产品价值的增强功能：

1. **完整管理后台** — 仪表盘、同步记录管理、手动重试
2. **可视化字段映射** — 管理后台拖拽式映射配置
3. **金蝶状态回传** — 双向同步闭环（审核/关闭状态回写宜搭）
4. **后续业务数据同步** — 付款、收货等后续流程数据
5. **钉钉告警通知** — 同步失败实时通知相关人员
6. **数据对比功能** — 宜搭vs金蝶数据差异检查

## Watch Out For

| Risk | Severity | Phase to Address |
|------|----------|-----------------|
| 金蝶会话过期导致同步失败 | High | Phase 2 |
| 宜搭回调丢失导致数据不一致 | High | Phase 3 |
| 主从数据非原子提交 | High | Phase 3 |
| 字段类型不匹配 | Medium | Phase 3 |
| 重复同步导致数据重复 | High | Phase 3 |
| 金蝶API限流 | Medium | Phase 2/4 |
| 宜搭表单结构变更 | Medium | Phase 5 |
| 凭证泄露 | High | Phase 1 |

## Architecture Summary

```
宜搭 ──Webhook──► API Gateway ──► Sync Engine ──► 金蝶WebAPI
                   │                  │
                   │            Field Mapping
                   │            Engine
                   │                  │
                   │            Celery Workers
                   │                  │
                   │            PostgreSQL
                   │            (sync state)
                   │
              Admin Dashboard ◄── REST API
```

**关键设计决策:**
- 事件驱动 + 定时补查：不纯依赖Webhook，Celery Beat定期补查保证不丢数据
- 原子同步任务：采购订单头+明细行作为单个任务提交
- 唯一业务键去重：基于宜搭表单实例ID保证幂等
- 分层架构：API Gateway → Sync Engine → Platform Connectors，各层职责清晰
