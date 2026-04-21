# Phase 4: Deployment & Verification - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-21
**Phase:** 04-deployment-verification
**Areas discussed:** Uvicorn 启动方式, HTTPS 与域名, 联调验证流程

---

## Uvicorn 启动方式

| Option | Description | Selected |
|--------|-------------|----------|
| 纯 uvicorn 单进程 | uvicorn app.main:app --host 0.0.0.0 --port 8000，简单可靠，Demo阶段请求量小 | ✓ |
| gunicorn + uvicorn worker | 多 worker 支持并发，但 Demo 阶段过重，Token 缓存多进程会重复 | |
| 你决定 | Claude 根据项目情况选择 | |

**User's choice:** 纯 uvicorn 单进程
**Notes:** 无

### Systemd 服务配置

| Option | Description | Selected |
|--------|-------------|----------|
| www-data 用户 + /opt/middleware | 专用服务用户，标准 Linux 服务部署方式 | ✓ |
| root 用户 + 家目录 | 简单粗暴，代码放 /root 下 | |
| 你决定 | Claude 根据最佳实践选择 | |

**User's choice:** www-data 用户 + /opt/middleware
**Notes:** 无

### 日志处理

| Option | Description | Selected |
|--------|-------------|----------|
| 仅 journald | stdout/stderr 进入 journalctl，简单够用 | |
| journald + 文件双写 | 同时写入 /var/log/yida-kingdee/，方便查看和 logrotate | ✓ |
| 你决定 | Claude 根据运维便捷性选择 | |

**User's choice:** journald + 文件双写
**Notes:** 无

---

## HTTPS 与域名

### 域名情况

| Option | Description | Selected |
|--------|-------------|----------|
| 已有域名 | 有域名且已解析 | |
| 无域名，用 IP 访问 | 用 IP + 自签名证书或直接 HTTP | ✓ |
| 有域名，待配置 DNS | 有域名但未解析 | |

**User's choice:** 无域名，用 IP 访问
**Notes:** 无

### HTTPS 策略

| Option | Description | Selected |
|--------|-------------|----------|
| 跳过 HTTPS，直接 HTTP | 不用 Nginx SSL，宜搭连接器支持 HTTP | ✓ |
| Nginx + 自签名证书 | 宜搭可能拒绝不受信任的证书 | |
| Nginx HTTP 反代（预留 HTTPS 升级） | 先不启用 SSL，将来加域名时切换 | |

**User's choice:** 跳过 HTTPS，直接 HTTP
**Notes:** 无

### Nginx 保留

| Option | Description | Selected |
|--------|-------------|----------|
| 不用 Nginx | Uvicorn 直接监听公网端口 | |
| 保留 Nginx HTTP 反代 | Uvicorn 监听 127.0.0.1，Nginx 监听 80，多一层但更规范 | ✓ |

**User's choice:** 保留 Nginx HTTP 反代
**Notes:** 无

---

## 联调验证流程

### 验证策略

| Option | Description | Selected |
|--------|-------------|----------|
| 宜搭连接器真实触发 | 需要真实表单数据提交 | ✓ |
| 手动测试优先，再接宜搭 | 先 curl 调通，再接宜搭 | |
| 两者并行 | 同时进行 | |

**User's choice:** 宜搭连接器真实触发
**Notes:** 无

### 宜搭配置支持

| Option | Description | Selected |
|--------|-------------|----------|
| 输出配置指南文档 | 只提供 URL、API Key、请求体模板 | |
| 代码兼容 + 调试指南 | 确保接口兼容宜搭连接器格式，提供调试建议 | ✓ |
| 全程协助配置 | Claude 协助配置宜搭连接器 | |

**User's choice:** 代码兼容 + 调试指南
**Notes:** 无

---

## Claude's Discretion

- Uvicorn 命令行参数细节
- Systemd unit 环境变量加载方式
- Nginx 具体 proxy 参数和超时
- 日志文件轮转策略
- 部署脚本实现方式

## Deferred Ideas

- HTTPS + Let's Encrypt — 等域名就绪
- Docker 容器化 — Demo 阶段不用
