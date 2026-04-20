# Pitfalls Research: 宜搭-金蝶中间件

**Researched:** 2026-04-20
**Domain:** Enterprise Integration Middleware (YiDa ↔ Kingdee)

## Critical Pitfalls

### 1. Token过期导致数据提交失败

**Warning Signs:**
- 金蝶API返回401错误码
- 日志中出现频繁的Token刷新
- 提交成功但数据不完整（Token中途过期）

**Prevention:**
- Token缓存 + 提前10分钟刷新（有效期7200秒，6600秒时刷新）
- 401自动重试机制（最多1次，防止无限递归）
- 线程安全的Token管理（单例模式）

**Phase:** Phase 1 — Token Manager模块必须实现

### 2. 宜搭OpenAPI数据结构与预期不符

**Warning Signs:**
- 字段取值为None/空
- 字段名包含中文字符或空格
- 子表单数据格式与文档描述不一致

**Prevention:**
- 先用Postman/curl测试宜搭OpenAPI返回的真实数据结构
- 数据转换层做防御性编程（.get()取值，默认值兜底）
- 字段映射配置化，便于快速调整

**Phase:** Phase 1 — Transform模块需处理

### 3. 金蝶API字段名或必填项变更

**Warning Signs:**
- 金蝶API返回字段校验错误
- 提交失败但Token有效
- 金蝶系统升级后接口行为变化

**Prevention:**
- 字段映射集中管理（transform.py单文件）
- 金蝶API错误信息完整记录，便于定位
- 关注金蝶版本更新通知

**Phase:** Phase 1 — Kingdee Service模块

### 4. 网络超时导致请求丢失

**Warning Signs:**
- 宜搭连接器报超时
- 中间件日志无请求记录
- 金蝶已创建订单但中间件认为失败

**Prevention:**
- 设置合理的HTTP超时时间（连接5s，读取30s）
- 宜搭连接器配置重试策略
- 响应中包含金蝶返回的单据编号，便于核对

**Phase:** Phase 1 — HTTP Client配置

### 5. 宜搭连接器Body格式错误

**Warning Signs:**
- 中间件收到的请求体解析失败
- formInstanceIdList为空或格式不对
- 宜搭连接器测试报422错误

**Prevention:**
- Router层严格校验请求体（Pydantic model）
- 返回清晰的错误信息帮助排查
- 提供宜搭连接器配置文档和示例

**Phase:** Phase 1 — Router模块

### 6. 中文字符编码问题

**Warning Signs:**
- 物料编码、供应商名称出现乱码
- 金蝶接收到非法字符
- JSON序列化/反序列化报错

**Prevention:**
- 统一使用UTF-8编码
- FastAPI默认JSONResponse确保中文正确处理
- httpx请求头指定Content-Type: application/json; charset=utf-8

**Phase:** Phase 1 — 全局

### 7. 并发请求下Token竞争

**Warning Signs:**
- 多个请求同时刷新Token
- Token刷新期间其他请求使用旧Token失败
- 内存中Token状态不一致

**Prevention:**
- asyncio.Lock保护Token刷新操作
- Token Manager使用单例模式
- 刷新期间其他请求等待而非各自刷新

**Phase:** Phase 1 — Token Manager

## Prevention Summary

| Pitfall | Phase | Module | Priority |
|---------|-------|--------|----------|
| Token过期 | Phase 1 | token_manager | Critical |
| 宜搭数据结构 | Phase 1 | yida_service | High |
| 金蝶字段变更 | Phase 1 | transform | High |
| 网络超时 | Phase 1 | config/http_client | Medium |
| Body格式 | Phase 1 | router | High |
| 编码问题 | Phase 1 | 全局 | Medium |
| Token竞争 | Phase 1 | token_manager | Medium |
