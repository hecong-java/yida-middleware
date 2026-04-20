# Research Summary: 宜搭-金蝶中间件

**Synthesized:** 2026-04-20

## Key Findings

### Stack
- **FastAPI + httpx + Pydantic v2** — 成熟的异步Python Web技术栈，适合API密集型中间件
- **Uvicorn + Nginx + Systemd** — 生产级部署方案，Demo阶段即可使用
- **python-dotenv + structlog** — 配置管理和结构化日志
- 拒绝Flask/Django/requests/Docker等过重或不适配的方案

### Table Stakes (Must-Have for v1)
- HTTP endpoint接收宜搭触发
- 宜搭OpenAPI数据查询
- 金蝶采购订单新增API调用
- 数据格式转换与billentry数组组装
- Token自动获取/缓存/刷新
- 请求/响应日志记录
- API Key入站鉴权

### Architecture
- 分层架构: Router → Service → External API
- 模块划分: config, router, yida_service, kingdee_service, transform, token_manager, logger
- 构建顺序: Config/Logger → Token Manager → YiDa Service → Transform → Kingdee Service → Router

### Watch Out For
- **Token过期** — 401自动重试 + 提前刷新是关键
- **宜搭数据结构** — 先实测真实API返回，再做映射
- **金蝶字段变更** — 字段映射集中管理便于调整
- **并发Token竞争** — asyncio.Lock保护刷新操作
- **中文编码** — 统一UTF-8

## Implications for Roadmap

1. Phase 1应覆盖全部Table Stakes，因为是Demo验证
2. Token Manager是最基础的依赖模块，需最先实现
3. 数据转换层（Transform）是核心价值所在，需要充分测试
4. 部署配置（Nginx/Systemd）应在代码完成后立即处理
