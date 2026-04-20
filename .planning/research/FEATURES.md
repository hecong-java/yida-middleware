# Features Research: 宜搭-金蝶中间件

**Researched:** 2026-04-20
**Domain:** Enterprise Integration Middleware

## Feature Categories

### 1. API Integration (Core)

**Table Stakes:**
- HTTP endpoint接收宜搭触发请求 (formUuid + formInstanceIdList)
- 宜搭OpenAPI表单数据查询
- 金蝶K3 Cloud采购订单新增
- 数据格式转换（宜搭字段 → 金蝶字段）
- 嵌套JSON数组组装（billentry）
- Token获取与缓存管理

**Differentiators:**
- 通用字段映射引擎（可配置化，无需硬编码）
- 多单据类型支持（采购订单之外的其他单据）

### 2. Authentication & Security

**Table Stakes:**
- 宜搭入站API Key鉴权
- 金蝶access_token自动获取与刷新
- 钉钉access_token获取
- Token过期自动重试（401处理）

**Differentiators:**
- 双向TLS认证
- OAuth2.0集成

### 3. Data Processing

**Table Stakes:**
- 数据清洗（空值处理、类型转换）
- 字段映射（宜搭字段名 → 金蝶字段名）
- 明细行数组组装

**Differentiators:**
- 多实例数据归纳分组
- 数据校验规则引擎
- 自定义转换脚本

### 4. Observability

**Table Stakes:**
- 请求/响应日志记录
- 错误日志与堆栈追踪
- 同步结果返回（成功/失败）

**Differentiators:**
- 结构化日志入库
- 实时监控仪表板
- 异常告警通知（钉钉/邮件）

### 5. Configuration Management

**Table Stakes:**
- 环境变量管理（.env）
- 敏感信息不硬编码

**Differentiators:**
- 可视化接口配置界面
- 字段映射可视化编辑
- 配置版本管理

## Feature Dependencies

```
API Integration ← Authentication (需要Token才能调用接口)
API Integration ← Data Processing (需要数据转换)
API Integration ← Configuration (需要配置信息)
Observability ← API Integration (需要记录请求)
```

## Anti-Features (Things to NOT Build)

| Feature | Why Not |
|---------|---------|
| 消息队列 | Demo阶段请求量小，同步处理即可 |
| 数据库 | Demo阶段无需持久化，日志文件足够 |
| 用户管理系统 | 中间件是系统间调用，不面向终端用户 |
| 复杂的权限系统 | API Key鉴权足够 |
| 实时WebSocket推送 | 金蝶API是请求-响应模式 |
