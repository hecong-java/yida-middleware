# 宜搭-金蝶中间件 — 用户操作手册

> **版本**: v1.0 · **生效日期**: 2026-06-08 · **代码基线**: Phase 1–8 + Phase 9(1–4) 已完成
> **目标读者**: 企业的 IT 管理员 / 后端开发人员 / 业务系统集成方
> **使用建议**: 第一次部署请按顺序读完第 1-3 章；日常配置请查第 4-6 章；故障排查查第 12 章

---

## 目录

### 第一部分：入门
- [第 1 章 系统概述](#第-1-章-系统概述)
- [第 2 章 环境与部署](#第-2-章-环境与部署)
- [第 3 章 管理后台入门](#第-3-章-管理后台入门)

### 第二部分：核心配置
- [第 4 章 方案管理（Scheme）— 宜搭→金蝶正向同步](#第-4-章-方案管理scheme--宜搭金蝶正向同步)
- [第 5 章 步骤链（SchemeStep）— 多步执行配置](#第-5-章-步骤链schemestep--多步执行配置)
- [第 6 章 回写规则（WritebackRule）— 审批/事件反向回写](#第-6-章-回写规则writebackrule--审批事件反向回写)

### 第三部分：场景案例
- [第 7 章 场景案例集](#第-7-章-场景案例集)
- [第 8 章 字段类型转换（22 种宜搭组件）](#第-8-章-字段类型转换22-种宜搭组件)
- [第 9 章 字段映射 1:1 与 1:N 进阶](#第-9-章-字段映射-11-与-1n-进阶)

### 第四部分：运营
- [第 10 章 监控与日志查询](#第-10-章-监控与日志查询)
- [第 11 章 告警与通知（DingTalk）](#第-11-章-告警与通知dingtalk)
- [第 12 章 故障排查](#第-12-章-故障排查)

### 第五部分：参考
- [第 13 章 API 速查](#第-13-章-api-速查)
- [第 14 章 附录](#第-14-章-附录)

---

# 第一部分：入门

## 第 1 章 系统概述

### 1.1 系统定位

本中间件是部署在企业内网的一组 **FastAPI 服务**，扮演"宜搭低代码平台"与"金蝶 K3 Cloud ERP"之间的**协议翻译器**。

**核心痛点**：钉钉宜搭的 HTTP 连接器无法在请求体中构造和传递**嵌套的 JSON 数组结构**（如金蝶采购订单的 `billentry` 明细行数组），本中间件填补这个空白。

**核心价值**：宜搭侧通过 HTTP 连接器触发中间件 → 中间件自动完成"查询宜搭表单 → 数据归纳清洗 → 组装金蝶 JSON → 提交采购订单"端到端流程，**业务侧无需编写后端代码**。

### 1.2 两种核心数据流

本系统围绕**两个互相独立**的核心实体展开：

| 实体 | 方向 | 触发源 | 用途 |
|---|---|---|---|
| **Scheme（方案）** | 宜搭 → 金蝶 | 宜搭 HTTP 连接器 | 把宜搭表单数据按预设映射提交到金蝶 API |
| **WritebackRule（回写规则）** | 金蝶/宜搭事件 → 宜搭 | 宜搭审批通过 / 金蝶 BOS 事件 | 把状态变更回写到宜搭表单字段 |

两个模块**完全独立**，可单独部署、单独使用。

### 1.3 架构概览

```
┌──────────────────────────────────────────────────────────────┐
│                      中间件服务（本系统）                       │
│                                                                │
│  ┌─────────────────────┐  ┌──────────────────────────────┐    │
│  │ Runtime layer       │  │  Admin layer (JWT)            │   │
│  │ /api/...            │  │  /admin/api/...               │   │
│  │ X-API-Key 鉴权      │  │  管理后台 REST                │   │
│  └─────────┬───────────┘  └──────────────┬───────────────┘   │
│            │                              │                    │
│  ┌─────────▼──────────────────────────────▼───────────────┐   │
│  │  Service layer (yida / kingdee / transform / step_exec) │  │
│  └─────────┬──────────────────────────────────────────────┘   │
│            │                                                    │
│  ┌─────────▼──────────────────────────────────────────────┐   │
│  │  Persistence layer (SQLAlchemy ORM, 7 tables, SQLite)   │   │
│  └────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────┘
        ▲                    ▲                      ▲
        │ HTTP               │ Webhook              │ HTTPS
        │ (X-API-Key)        │ (HMAC / token URL)   │ (JWT)
        │                    │                      │
┌───────┴──────┐    ┌────────┴────────┐    ┌────────┴────────┐
│   钉钉宜搭    │    │  钉钉宜搭审批     │    │  浏览器 (管理员)  │
│   HTTP 连接器 │    │  回调 / 金蝶 BOS │    │                  │
└──────────────┘    └─────────────────┘    └─────────────────┘
```

### 1.4 名词解释

| 名词 | 含义 |
|---|---|
| **appType** | 宜搭应用编码（如 `APP_IS2RZH0YF2W4QTTX6RRP`） |
| **formUuid** | 宜搭表单 UUID（一个应用下可有多个表单） |
| **formInstanceId / formInstanceIdList** | 宜搭表单实例 ID（单条/批量） |
| **systemToken** | 宜搭应用系统 Token（在宜搭应用管理中获取） |
| **userId** | 宜搭操作员 userId（用于 API 调用身份） |
| **componentId** | 宜搭组件 ID（如 `textField_mn79ji9x`） |
| **明细表 / Subform** | 宜搭中可重复行的子表组件（TableField） |
| **billentry** | 金蝶采购订单的明细行数组字段名（约定） |
| **target_api_path** | 金蝶 API 相对路径（如 `pm/pm_purorderbill/add`） |
| **KINGDEE_API_PREFIX** | 金蝶 API 路径前缀（默认 `/kapi/v2/lyw8/`） |
| **DingTalk 机器人** | 钉钉群自定义机器人（webhook URL + 签名 secret） |
| **HMAC-SHA256 签名** | 金蝶 BOS webhook 验签算法（`x-kd-signature` 头） |

### 1.5 适用场景清单

| 场景编号 | 场景名称 | 涉及模块 |
|---|---|---|
| **S-01** | 宜搭采购申请单 → 金蝶采购订单（基础） | Scheme |
| **S-02** | 宜搭销售订单 → 金蝶销售订单 | Scheme |
| **S-03** | 多明细行（多物料） | Scheme（明细表） |
| **S-04** | 多步骤链式（先建单后关联附件） | Scheme 多 Step |
| **S-05** | 宜搭审批通过后回写"已审批"状态 | WritebackRule |
| **S-06** | 金蝶审批后把单据号回写宜搭 | SchemeStep(kingdee_webhook) |
| **S-07** | 1:N 字段映射（一个宜搭字段→多个金蝶字段） | 进阶（受限） |
| **S-08** | 同一 Scheme 触发多实例批量同步 | Scheme（默认行为） |
| **S-09** | 自定义常量字段（组织编码、单据类型） | Scheme.constant_fields |
| **S-10** | 失败告警推送到钉钉群 | AlertConfig |

---

## 第 2 章 环境与部署

### 2.1 系统要求

| 项目 | 要求 |
|---|---|
| **操作系统** | Linux（生产推荐）/ Windows / macOS（开发） |
| **Python** | 3.10+ |
| **数据库** | SQLite（默认，文件在 `data/middleware.db`） |
| **内存** | ≥ 512MB |
| **端口** | 默认 8000（Uvicorn）+ 80/443（Nginx） |
| **网络** | 能访问 `api.dingtalk.com` 和金蝶 K3 Cloud 域名 |
| **进程管理** | Systemd（生产）/ 直接运行（开发） |

### 2.2 环境变量清单（必读）

`app/core/config.py` 加载 `.env` 文件，**必填字段缺失时应用启动即失败（fail-fast）**。

#### 2.2.1 必填（缺失则启动失败）

```bash
# 中间件自身
API_KEY=                      # 宜搭→中间件的 X-API-Key 头鉴权值

# 钉钉 / 宜搭
DINGTALK_APP_KEY=             # 钉钉开放平台 AppKey
DINGTALK_APP_SECRET=          # 钉钉 AppSecret

# 金蝶
KINGDEE_HOST=                 # 金蝶 K3 Cloud base URL，如 https://xxx.kingdee.com
KINGDEE_APP_ID=               # 金蝶 OAuth2 client_id
KINGDEE_APP_SECRET=           # 金蝶 OAuth2 client_secret
KINGDEE_USERNAME=             # OAuth2 token 调用的登录用户名
KINGDEE_ACCOUNT_ID=           # 金蝶账号中心 ID（accountId 参数）
KINGDEE_IDENTITY=             # 金蝶 x-acgw-identity 头值
```

#### 2.2.2 推荐配置（生产必改）

```bash
JWT_SECRET=                   # 管理后台 JWT 签名密钥，默认 "change-me-in-production" 必须改
DATABASE_URL=                 # 默认 sqlite+aiosqlite:///./data/middleware.db
```

#### 2.2.3 选填（有默认值）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `KINGDEE_API_PREFIX` | `/kapi/v2/lyw8/` | 金蝶 API 路径前缀 |
| `KINGDEE_API_APP_ID` | `NEIBU` | `X-KDApi-AppID` 头值 |
| `KINGDEE_WEBHOOK_SECRET` | `""` | 金蝶 BOS webhook HMAC 签名密钥；**空则不验签（生产不推荐）** |
| `DINGTALK_HOST` | `https://oapi.dingtalk.com` | 钉钉老域名 |
| `YIDA_HOST` | `https://api.dingtalk.com` | 宜搭新 API 域名 |
| `YIDA_APP_TYPE` | `""` | 宜搭 appType 兜底（入参为 process/default/"" 时使用） |
| `YIDA_FORM_UUID` | `""` | 宜搭 formUuid 兜底 |
| `YIDA_SYSTEM_TOKEN` | `""` | 宜搭 systemToken 兜底 |
| `YIDA_USER_ID` | `""` | 宜搭 userId 兜底 |
| `JWT_ALGORITHM` | `HS256` | JWT 算法 |
| `JWT_EXPIRE_MINUTES` | `480` | JWT 有效期（8 小时） |
| `DINGTALK_WEBHOOK_URL` | `""` | 同步失败告警 webhook URL（可被 Admin AlertConfig 覆盖） |
| `DINGTALK_WEBHOOK_SECRET` | `""` | 同上签名 secret |
| `SYNC_DEDUP_WINDOW_SECONDS` | `120` | 同步去重窗口（秒） |
| `LOG_LEVEL` | `INFO` | 日志级别 |
| `SERVER_PORT` | `8000` | Uvicorn 监听端口 |
| `LOG_DIR` | `""` | 日志目录；空 → stdout only |

### 2.3 首次启动

```bash
# 1. 安装依赖
pip install -r requirements.txt
# 或
pip install -e .

# 2. 准备 .env
cp .env.example .env  # 复制模板
vim .env               # 填入真实凭证

# 3. 数据库迁移
alembic upgrade head

# 4. 启动服务（开发）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 5. 启动服务（生产 Systemd）
sudo systemctl daemon-reload
sudo systemctl enable yida-kingdee
sudo systemctl start yida-kingdee
sudo systemctl status yida-kingdee
```

启动时 `app/main.py:lifespan` 会自动：
- 建表（如未迁移）
- 种子 admin/admin（`db/seed.py:47-57`）
- 种子空 AlertConfig（id=1）
- 种子 KingdeeFieldCatalog 29 行（仅当表为空时）

### 2.4 数据库初始化

#### 2.4.1 默认数据库结构（7 张表）

| 表名 | 用途 | 关键字段 |
|---|---|---|
| `schemes` | 方案配置 | `id(UUID)/name/yida_*/field_mapping/...` |
| `scheme_steps` | 步骤链 | `id/scheme_id/step_order/trigger_type/target_type/target_api_path` |
| `writeback_rules` | 回写规则 | `id/webhook_token(field_mapping_json)/is_active` |
| `writeback_logs` | 回写审计 | `id/rule_id/form_instance_id/status/updated_fields` |
| `sync_logs` | 同步审计 | `id/scheme_id/status/kingdee_response/error_message` |
| `kingdee_field_catalog` | 金蝶字段字典 | `id/field_name/label/category/is_required` |
| `admin_users` | 管理员账号 | `id/username/hashed_password/must_change_password` |
| `alert_config` | 告警单例 | `id=1/webhook_url/secret/enabled` |
| `idempotency_records` | 幂等记录 | `id(SHA256)/response_data/expires_at`（**当前未使用**） |

#### 2.4.2 数据库迁移

```bash
# 应用最新迁移
alembic upgrade head

# 查看迁移历史
alembic history

# 降级到指定版本（谨慎！）
alembic downgrade -1

# 自动生成迁移（修改 ORM 后）
alembic revision --autogenerate -m "add new field"
```

#### 2.4.3 备份

```bash
# SQLite 简单备份
cp data/middleware.db data/middleware.db.backup-$(date +%Y%m%d)

# 自动化备份（推荐每日）
0 2 * * * cp /opt/yida-kingdee/data/middleware.db /backup/middleware-$(date +\%Y\%m\%d).db
```

### 2.5 端口与网络

| 端口 | 服务 | 用途 |
|---|---|---|
| 8000 | Uvicorn (内部) | FastAPI 应用监听 |
| 80 | Nginx (HTTP) | 反向代理 + 重定向到 HTTPS |
| 443 | Nginx (HTTPS) | 对外服务终结 SSL |

**Nginx 反向代理**（`deploy/nginx.conf`）：

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

### 2.6 升级与迁移

```bash
# 1. 拉取新代码
git pull

# 2. 查看新增迁移
alembic history

# 3. 应用迁移（不重启服务也可，但要重启让代码生效）
alembic upgrade head

# 4. 重启服务
sudo systemctl restart yida-kingdee
```

**数据兼容**：Phase 9 引入的 1:N 字段映射会自动把已存在的 1:1 数据 wrap 为 1:N list 形态（迁移 `a1b2c3d4e5f6_add_scheme_field_mapping.py`）。

---

## 第 3 章 管理后台入门

### 3.1 首次登录

1. 浏览器访问 `https://<server>/admin/`
2. 自动跳转到 `/admin/login`
3. 默认账号：`admin` / `admin`
4. **首次登录强制改密**（`must_change_password=True`，第 3.2 节）

### 3.2 强制改密

**为什么要改？** 默认 `JWT_SECRET="change-me-in-production"` 是公开默认值，**生产部署必须改**。同时改 admin 密码防止被默认口令攻击。

操作步骤：
1. 登录后自动跳 `/admin/change-password`
2. 输入旧密码（admin）
3. 输入新密码（建议 12+ 字符、含大小写数字符号）
4. 确认新密码
5. 提交 → 跳到 `/admin/`

**生产部署建议**：
```bash
# 1. 改 .env JWT_SECRET
JWT_SECRET=$(openssl rand -hex 32)
# 2. 重启服务
sudo systemctl restart yida-kingdee
```

### 3.3 控制台 Dashboard

`/admin/` 显示：
- 24 小时内同步成功/失败/错误次数
- 最近 10 条失败记录
- 活跃方案数
- 启用告警状态

### 3.4 菜单导航

| 菜单 | 路径 | 用途 |
|---|---|---|
| 控制台 | `/admin/` | 24h 统计 |
| 方案管理 | `/admin/schemes` | Scheme CRUD |
| 回写规则 | `/admin/writeback-rules` | WritebackRule CRUD |
| 同步日志 | `/admin/logs` | SyncLog 查询 |
| 告警设置 | `/admin/settings/alerts` | DingTalk 机器人配置 |

### 3.5 用户与权限

> **当前版本**：仅支持单 admin 账号。**多用户/角色权限规划中**（不在 v1 范围）。

如果需要新增管理员：
```bash
# 进入应用容器 / 运行环境
python -c "
import asyncio
from app.db.base import async_session
from app.db.models import AdminUser
from app.auth.auth import get_password_hash

async def add():
    async with async_session() as s:
        s.add(AdminUser(
            username='newadmin',
            hashed_password=get_password_hash('NewP@ssw0rd!'),
            must_change_password=True,
        ))
        await s.commit()
asyncio.run(add())
"
```

### 3.6 自动登出与 Token

- JWT 默认有效期 **8 小时**（`JWT_EXPIRE_MINUTES=480`）
- 401 响应自动清 token 跳登录页（`services/api.ts:19-28`）
- 修改 `.env` 的 `JWT_EXPIRE_MINUTES` 可调整

---

# 第二部分：核心配置

## 第 4 章 方案管理（Scheme）— 宜搭→金蝶正向同步

### 4.1 概念

**Scheme（方案）**是"宜搭→金蝶"数据流的核心配置。一个 Scheme 描述：
- **从哪个宜搭表单**（appType + formUuid + systemToken + userId）
- **怎么映射字段**（field_mapping：宜搭 componentId → 金蝶字段名）
- **用哪些常量**（constant_fields：组织编码、单据类型等）
- **怎么拆分明细行**（subform_component_id）

Scheme **只关心宜搭**——所有金蝶相关的配置（API 路径、HTTP 方法、headers）**全部下放**到 SchemeStep（Phase 7 重构后的设计）。这意味着同一个 Scheme 可以被多个不同的 Step 复用。

### 4.2 创建方案

**前置准备**：
- 已拿到宜搭 4 个值（`appType` / `formUuid` / `systemToken` / `userId`）
- 已知道明细表 componentId（可后续在 Steps 页配）

**操作**：
1. 进入 **方案管理 → 新建方案** (`/admin/schemes/create`)
2. 填写：

| 字段 | 必填 | 说明 | 示例 |
|---|---|---|---|
| 方案名 | ✓ | 业务命名 | 宜搭采购申请→金蝶采购订单 |
| 描述 | | 业务说明 | 接收宜搭《采购申请单》后调金蝶 `pm/pm_purorderbill/add` |
| `yida_app_type` | ✓ | 宜搭 appType | `APP_IS2RZH0YF2W4QTTX6RRP` |
| `yida_form_uuid` | ✓ | 宜搭表单 UUID | `FORM-XXXX-XXXX` |
| `yida_system_token` | ✓ | 宜搭系统 Token | `st-XXXXXXXXX` |
| `yida_user_id` | ✓ | 宜搭 userId | `user-XXXX` |
| `is_active` | | 默认勾选 | ☑ |

3. 点"**保存**" → 跳回方案列表
4. **复制 Scheme ID**（UUID 形态，宜搭连接器配置要填）

### 4.3 字段映射配置

进入 **步骤配置** 页 (`/admin/schemes/{id}/steps`)，先点"**同步宜搭组件**"拉取字段元数据，然后配置：

#### 4.3.1 字段映射（field_mapping）

对**每个宜搭字段**，输入对应的**金蝶字段名**：

| 宜搭字段（componentId） | → 金蝶字段名 | 说明 |
|---|---|---|
| `textField_supplier` | `supplier_number` | 供应商编码 |
| `dateField_biztime` | `biztime` | 订单日期 |
| `selectField_owner` | `ownertype_id` | 采购组织 |
| `tableField_mn79jia6` | `billentry` | **明细表容器**（约定名） |
| `textField_mn79ji9b` | `material_number` | 明细行：物料编码 |
| `numberField_mn79ji9c` | `qty` | 明细行：数量 |

**明细表（subform）映射规则**：
- 明细表**本身**的 componentId → 映射为金蝶字段名 `billentry`（金蝶约定）
- 明细表**内部每个字段** → 各自映射为金蝶 entry 字段（`material_number`/`qty`/`price`/`taxrate`/`unit_number` 等）

#### 4.3.2 常量字段（constant_fields）

不来自宜搭的固定值：

```json
{
  "org_number": "hnnl8888",
  "billtype_number": "pm_PurOrderBill_STD_BT_S",
  "creator": "yida-sync"
}
```

#### 4.3.3 组织字段（entry_org_fields）

明细行级"组织编码"自动填充字段列表：

```json
{ "ownertype_id": "org_number" }
```

表示明细行的 `ownertype_id` 字段自动从主表的 `org_number` 拷贝。

### 4.4 同步宜搭组件

**什么时候用**：第一次创建方案、宜搭侧新增字段后。

**操作**：
1. 在 Steps 页顶部点"**同步宜搭组件**"
2. 中间件调 `GET https://api.dingtalk.com/v1.0/yida/forms/definitions/{appType}/{formUuid}` 拉组件元数据
3. 返回的 components 缓存在 `Scheme.form_components`（含 `synced_at` 时间戳）
4. 前端按主表/明细表分组展示，每个字段显示：label、type、required、componentId
5. 若失败：检查宜搭 systemToken/userId 是否有效、appType/formUuid 是否正确

### 4.5 启用/停用方案

- **启用** (`is_active=True`)：同步端点 `/api/purchase-order/sync` 会加载此方案
- **停用** (`is_active=False`)：端点返回 `success=False, error="Scheme '...' not found or inactive"`

**注意**：停用不删除数据，**只是同步端点忽略**。停用是软开关，配合"删除"硬删要谨慎。

### 4.6 编辑与删除

#### 4.6.1 编辑

- 方案列表 → 某行"**编辑**"按钮 → 跳 `/admin/schemes/{id}/edit`
- 改完点"**保存**" → 跳回列表

**注意**：编辑不影响**已记录的 SyncLog**。`SyncLog.scheme_id` 仍指向该方案 ID。

#### 4.6.2 删除

- 方案列表 → 某行"**删除**"按钮 → 弹确认
- **硬删除**（`schemes.py:210`）→ 级联删除 `scheme_steps`（`cascade="all, delete-orphan"`）
- **不级联删除 `sync_logs`**（保留审计）

### 4.7 复制方案

**当前 UI 未提供**。如需复制，手工操作：
```sql
-- 1. 复制 Scheme
INSERT INTO schemes (id, name, ...) SELECT '<new-uuid>', name || ' (副本)', ... FROM schemes WHERE id = '<src-id>';
-- 2. 复制 Steps
INSERT INTO scheme_steps (id, scheme_id, step_order, ...) SELECT '<new-step-uuid>', '<new-uuid>', step_order, ... FROM scheme_steps WHERE scheme_id = '<src-id>';
```

或通过 API：
```bash
curl -X POST https://<server>/admin/api/schemes \
  -H "Authorization: Bearer <jwt>" \
  -d @src-scheme-payload.json
```

---

## 第 5 章 步骤链（SchemeStep）— 多步执行配置

### 5.1 概念

**SchemeStep（步骤）**是 Scheme 的"执行单元"。一个 Scheme 可包含 **1..N 个 Step**，按 `step_order` 升序串行执行。

**关键设计（Phase 7 后）**：所有金蝶相关配置（API 路径、HTTP 方法、headers）**只在 Step 上配**。Scheme 自身**不关心**调用哪个金蝶 API。

### 5.2 4 种触发/目标组合

`step_executor.py:222-537` 支持的 4 种 `trigger_type × target_type` 组合：

| 触发 / 目标 | `kingdee_api` | `yida_writeback` |
|---|---|---|
| **`yida_trigger`** | **宜搭触发的正向往金蝶推单**（最常用） | — |
| **`kingdee_webhook`** | — | **金蝶事件推送触发查询后回写宜搭** |
| **`kingdee_query`** | **主动查金蝶**（参数来自 `field_mapping`） | **查金蝶后回写宜搭** |
| **`yida_query`** | **查宜搭后调金蝶**（用于多轮同步） | — |

**最常见组合**：`yida_trigger + kingdee_api`（前端 UI 默认选项）。

### 5.3 创建步骤

在 Steps 页 → "**添加步骤**"：

| 字段 | 必填 | 说明 |
|---|---|---|
| `step_order` | ✓ | 序号；`(scheme_id, step_order)` 唯一 |
| `name` | | 步骤展示名 |
| `trigger_type` | ✓ | 4 选 1 |
| `target_type` | ✓ | 2 选 1（与 trigger_type 组合见上表） |
| `target_api_path` | | **金蝶 API 相对路径**（如 `pm/pm_purorderbill/add`） |
| `http_method` | | 默认 `POST` |
| `retry_count` | | 默认 `3`（仅超时/异常重试，业务错误不重试） |
| `timeout_seconds` | | 默认 `30` |
| `subform_component_id` | | 覆盖 Scheme 级（一般不需要） |
| `entry_id_yida_field` | | 覆盖 Scheme 级 |
| `field_mapping` | JSON | **仅当 `trigger_type` 是 `kingdee_query`/`kingdee_webhook` 时**：构造金蝶查询参数 |
| `response_mapping` | JSON | `{output_name: jsonpath}`；从此步骤响应中提取字段供 `${stepN.field}` 引用 |
| `constant_fields` | JSON | 覆盖 Scheme 级同名键 |
| `extra_headers` | JSON | HTTP 自定义请求头 |

**完整 JSON 示例**（`yida_trigger + kingdee_api`）：

```json
{
  "step_order": 1,
  "name": "提交金蝶采购订单",
  "trigger_type": "yida_trigger",
  "target_type": "kingdee_api",
  "target_api_path": "pm/pm_purorderbill/add",
  "http_method": "POST",
  "retry_count": 3,
  "timeout_seconds": 30,
  "field_mapping": {},
  "response_mapping": {},
  "constant_fields": { "org_number": "hnnl8888" },
  "entry_constant_fields": {},
  "entry_org_fields": {},
  "extra_headers": {},
  "subform_component_id": "",
  "entry_id_yida_field": "",
  "webhook_identifier_field": "",
  "webhook_identifier_aliases": [],
  "writeback_fields": []
}
```

### 5.4 拖拽排序

- Steps 页的"步骤链"卡片用 **dnd-kit** 实现拖拽
- 长按步骤卡片可拖动调整顺序
- 释放后自动重排 `step_order`
- 注意：拖拽后必须**保存步骤链**才生效

### 5.5 干跑测试（单步）

**用途**：测试某个 Step 的字段映射是否正确，**不调金蝶**。

**操作**：
1. 展开某个 Step 卡片
2. 点"**单步测试**"
3. 弹窗输入一个真实 `formInstanceId`
4. 中间件拉取该实例 → 跑该 Step 的 transform → 返回**构造的 payload + 转换结果**（JSON 树展示）
5. 确认字段都正确

对应 API：`POST /admin/api/schemes/{id}/preview-mapping { step_index, form_instance_id }`

### 5.6 干跑测试（全流程）

**用途**：跑整个 Step 链，验证多步串联是否正确。

**操作**：
1. Steps 页底部点"**全流程测试**"
2. 弹窗输入 `formInstanceId`
3. 中间件按顺序执行所有 Step，**不调金蝶**，**不写 SyncLog**，**不触发告警**（`dry_run=True`）
4. 返回每步的中间结果和最终构造的金蝶 payload

对应 API：`POST /admin/api/schemes/{id}/test-flow { form_instance_id }`

### 5.7 步骤数据传递 `${stepN.fieldName}`

**用途**：让后执行的 Step 引用前序 Step 的输出。

**语法**：`${step1.billno}`、`${step2.data.result[0].id}` 等。

**解析规则**（`step_executor.py:39-74`）：
- 路径按 `.` 切分
- 字典取 key；列表用 int 索引
- **Phase 9 行为**：当解析到的值是 list，取第一个**非空**元素；空列表解析为 `""`
- 单值字符串原样返回

**典型用法**：
```
Step 1: yida_trigger → kingdee_api   (调金蝶 add，返回 billno)
   response_mapping = {"billno": "data.result[0].billno"}

Step 2: yida_trigger → kingdee_api   (调金蝶另一接口，参数含 billno)
   field_mapping = {"trdbillno": "${step1.billno}"}
   → Step 2 调金蝶时 trdbillno 字段被替换为 Step 1 返回的 billno
```

### 5.8 步骤执行语义

`step_executor.py:544-656` 定义：
1. **顺序执行**：按 `step_order` 升序
2. **失败停止**：任一步骤失败 → 整个 chain 失败（不重试已成功的步骤）
3. **错误重试**：仅对**超时/异常**重试 `retry_count` 次；**业务错误**（如金蝶 401/422）**不重试**
4. **响应提取**：`response_mapping` 决定下一步能引用哪些字段；空 `response_mapping` → 整个 raw result 可引用

### 5.9 常见问题

| 问题 | 原因 | 解决 |
|---|---|---|
| Step 配置保存后顺序错乱 | 拖拽后没点"保存步骤链" | 拖拽完一定要点保存 |
| 单步测试报错"找不到宜搭字段" | `appType/formUuid/systemToken/userId` 错 | 回到 Scheme 列表检查 4 个必填 |
| 步骤链只跑第一步就停了 | 第一步失败；检查 `error_message` | 优先排查第一步的常量字段 |
| `${step1.billno}` 解析为空 | Step 1 的 `response_mapping` 没配 | 配置 `response_mapping: {"billno": "data.result[0].billno"}` |

---

## 第 6 章 回写规则（WritebackRule）— 审批/事件反向回写

### 6.1 概念

**WritebackRule（回写规则）**是**独立于 Scheme**的反向回写模块。

**业务场景**：
- 宜搭工作流**审批通过**后，触发中间件**更新宜搭表单字段**（如把状态字段改为"已审批"）
- **不涉及金蝶**（这是和 Scheme 的根本区别）

**与 Scheme 的关键差异**：

| 维度 | Scheme | WritebackRule |
|---|---|---|
| 触发源 | 宜搭 HTTP 触发器 | 宜搭审批 webhook |
| 中间件做什么 | 调宜搭拉数据 → 调金蝶推单 | 接收宜搭 callback → 调宜搭 update API |
| 涉及金蝶 | ✅ 必须 | ❌ 完全无关 |
| 业务场景 | 宜搭填单→金蝶落单 | 宜搭审批通过→回写宜搭字段 |
| 字段映射方向 | 宜搭 → 金蝶 | 宜搭 → 宜搭（值映射） |

**关键设计**：`field_mapping_json` 的"金蝶目标"在语义上其实是"**宜搭目标字段 ID**"——因为回写是更新原宜搭表单。命名"金蝶"只是历史习惯。

### 6.2 适用场景

| 场景 | 配置示例 |
|---|---|
| 审批通过后改状态字段 | `{"textField_status": ["已审批"]}` |
| 审批通过后记录时间 | `{"dateField_approved_at": ["2026-06-08"]}` |
| 1:N 状态分发（同一值写到多个字段） | `{"textField_main": ["已审批"], "textField_status_2": ["已审批"]}` |

### 6.3 创建规则

**前置准备**：
- 已拿到目标宜搭表单的 4 个值（`appType` / `formUuid` / `systemToken` / `userId`）
- 目标宜搭表单**已有**目标字段的 componentId

**操作**：
1. 进入 **回写规则** (`/admin/writeback-rules`) → **新建规则**
2. 填写：

| 字段 | 必填 | 说明 |
|---|---|---|
| 规则名 | ✓ | 业务命名 |
| `yida_app_type` | ✓ | 目标宜搭 appType |
| `yida_form_uuid` | ✓ | 目标宜搭 formUuid |
| `yida_system_token` | ✓ | 目标宜搭 systemToken |
| `yida_user_id` | ✓ | 目标宜搭 userId |
| `is_active` | | 默认勾选 |
| `field_mapping_json` | | 字段映射（详见 6.4） |

3. 保存 → 弹出"**回调地址**"提示框，复制 URL 形如：
   ```
   https://<server>/api/yida-writeback/webhook/<webhook_token>
   ```
4. 在宜搭工作流"通过"节点配置 HTTP 连接器 POST 该 URL

### 6.4 字段映射（1:N 形态）

**当前 WritebackRules UI 已支持 1:N**（Phase 9 P09-04 落地）。每个源字段可加/删多个目标 input。

**配置示例**：
```json
{
  "textField_status": ["已审批", "审核通过", "APPROVED"],
  "dateField_approved_at": ["已审批"]
}
```

**实际构造的 formData**（`routers/yida_writeback.py:_build_form_data`）：
```json
{
  "textField_status": "已审批",
  "textField_status_2": "审核通过",
  "textField_status_3": "APPROVED",
  "dateField_approved_at": "已审批"
}
```

**注意**：v1 的后缀机制是"防御性 fallback"——主要场景是**单元素 list**（即同一个宜搭字段写一个值），多元素 list 用后缀名约定。

**前提**：宜搭表单里必须有 `textField_status_2` 和 `textField_status_3` 这两个**实际存在的字段**（`textField_status_2` 不是占位符，是真实的 componentId）。

### 6.5 同步宜搭组件

同 Scheme：点"**同步宜搭组件**" → 中间件拉组件元数据 → 缓存在 `component_cache_json` → 前端按主表分组展示。

### 6.6 在宜搭工作流中配置

**步骤**：
1. 打开宜搭工作流编辑器
2. 选择"**审批通过**"节点（或类似的事件触发节点）
3. 添加"**HTTP 连接器**"
4. 配置：
   - **URL**：步骤 6.3 复制的回调地址
   - **方法**：POST
   - **Body**：默认即可（中间件会从 `formInstanceIdList`/`eventData`/`data` 多路径提取）
5. 保存并发布工作流

### 6.7 软删除

- `DELETE /admin/api/writeback-rules/{id}` **不真删**：设置 `is_active=False`（`writeback_rules.py:184-202`）
- 原因：审计追溯需要
- 软删除后规则**不再接收 webhook**（`webhook_token` 唯一但 `is_active=False` 端点会忽略）

### 6.8 触发流程详解

```
宜搭审批通过
  │
  │ 宜搭工作流 HTTP 连接器
  │ POST /api/yida-writeback/webhook/{webhook_token}
  │ (无 X-API-Key 鉴权，靠 token 唯一)
  ▼
app/routers/yida_writeback.py:receive_webhook
  │
  │ 1. parse JSON
  │ 2. 查 WritebackRule WHERE webhook_token={token} AND is_active=True
  │ 3. _extract_form_instance_id(payload) — 多路径尝试
  │ 4. _build_form_data(field_mapping_json)
  │    1:N 形态处理: 单元素 list → 拆为标量；多元素 list → 主字段+_2,_3 后缀
  │ 5. update_form_instance(formInstanceId, form_data, ...)  ←  yida_service.py:282-353
  │ 6. 写 WritebackLog (success/failed/error)
  │ 7. 返回 JSON { success, formInstanceId, result }
  ▼
```

### 6.9 常见问题

| 问题 | 原因 | 解决 |
|---|---|---|
| Webhook 触发后中间件没反应 | URL 路径 token 错误 | 复制时**完整复制** token（UUID 36 字符） |
| 查不到 rule | `is_active=False` | 在列表页"启用" |
| formData 写不进去 | 宜搭字段 componentId 错 | 用"同步宜搭组件"重新拉取 |
| 多目标字段没生效 | 宜搭侧缺 `_2`、`_3` 后缀字段 | 在宜搭表单**手动新建**对应 componentId 的字段 |

---

# 第三部分：场景案例

## 第 7 章 场景案例集

### 7.1 场景 S-01: 宜搭采购申请单 → 金蝶采购订单（最常见）

**业务需求**：业务人员在宜搭提交《采购申请单》→ 自动在金蝶生成《采购订单》。

**前置准备**：
- 宜搭应用《采购申请单》含明细表（多物料行）
- 金蝶采购订单新增 API：`pm/pm_purorderbill/add`
- 已知采购组织编码 `hnnl8888`、单据类型 `pm_PurOrderBill_STD_BT_S`

**配置步骤**：
1. 管理后台 → **方案管理 → 新建方案**
2. 填写 4 个宜搭必填 + 方案名
3. 进入"步骤配置"页 → "**同步宜搭组件**"
4. 字段映射：

| 宜搭字段 | → 金蝶字段 |
|---|---|
| `textField_supplier` | `supplier_number` |
| `dateField_biztime` | `biztime` |
| `selectField_dept` | `ownertype_id` |
| `tableField_mn79jia6`（明细表） | `billentry` |
| `textField_mn79ji9b`（明细行：物料编码） | `material_number` |
| `numberField_mn79ji9c`（明细行：数量） | `qty` |
| `numberField_mn79ji9d`（明细行：单价） | `price` |
| ... | ... |

5. 常量字段：
   ```json
   {
     "org_number": "hnnl8888",
     "billtype_number": "pm_PurOrderBill_STD_BT_S"
   }
   ```
6. 创建 Step：`yida_trigger + kingdee_api`，`target_api_path = pm/pm_purorderbill/add`
7. 点"**全流程测试**" → 输入真实 `formInstanceId` → 确认构造的 payload 正确
8. 复制 Scheme ID，配置到宜搭工作流 HTTP 连接器

**触发后效果**：
- 宜搭工作流触发 → 中间件查宜搭 → 调金蝶 add → 金蝶返回成功 → 中间件返回 `{success: true, data: {...}}` → 宜搭工作流继续
- `sync_logs` 表多一条 success 记录

### 7.2 场景 S-02: 多步骤链式（先建单后关联附件）

**业务需求**：先创建金蝶采购订单，再调另一个金蝶 API 上传附件并关联到刚建的订单。

**配置步骤**：
1. 在 S-01 基础上，新增 Step 2：
   - `step_order: 2`
   - `trigger_type: yida_trigger`
   - `target_type: kingdee_api`
   - `target_api_path: pm/pm_purorderbill/uploadAttachment`（虚构，实际以金蝶文档为准）
2. 配置 `response_mapping`：
   - Step 1：`response_mapping: {"billno": "data.result[0].billno"}`
3. 配置 Step 2 引用：
   - `field_mapping: {"trdbillno": "${step1.billno}", "attachment_url": "..."}`

**触发后效果**：
- Step 1 成功 → 提取 billno → Step 2 把 billno 作为参数上传附件
- 任一失败 → 整体失败（不重试已成功的步骤）

### 7.3 场景 S-03: 宜搭审批通过后回写"已审批"状态

**业务需求**：宜搭工作流审批通过后，把表单上的"状态"字段自动改为"已审批"。

**配置步骤**：
1. 管理后台 → **回写规则 → 新建规则**
2. 填写目标宜搭表单的 4 个必填
3. 同步宜搭组件
4. 字段映射：
   ```json
   {
     "textField_status": ["已审批"]
   }
   ```
5. 保存 → 复制回调地址
6. 宜搭工作流"通过"节点配 HTTP 连接器 → POST 该 URL

**触发后效果**：
- 宜搭工作流"通过" → HTTP 连接器 POST `/api/yida-writeback/webhook/{token}` → 中间件解析 → 调宜搭 update API → 字段被更新
- `writeback_logs` 表多一条 success 记录

### 7.4 场景 S-04: 金蝶审批后把单据号回写宜搭

**业务需求**：金蝶采购订单审批通过后，把金蝶单据号回写到宜搭表单（供业务人员查询金蝶状态）。

**配置**：此场景属于 SchemeStep 的 `kingdee_webhook + yida_writeback` 组合，需要：
1. 在 S-01 方案下新增 Step 2
2. `trigger_type: kingdee_webhook`
3. `target_type: yida_writeback`
4. `target_api_path`: 金蝶查询 API 路径（按金蝶 BOS webhook 文档）
5. `webhook_identifier_field: billno`（金蝶推送数据中"标识单据"的字段名）
6. `field_mapping`：从金蝶响应提取字段映射到宜搭字段

**注意**：
- 金蝶 BOS 回调需要 HMAC-SHA256 签名（`KINGDEE_WEBHOOK_SECRET` 必须配）
- 中间件会调金蝶查询 API → 拿最新数据 → 调宜搭 update API
- 同步 → 反向的镜像流程，复杂度高

### 7.5 场景 S-05: 明细行（多物料）配置

**业务需求**：宜搭明细表含 10 行物料，中间件自动展开为金蝶的 `billentry` 数组。

**配置**：
- 明细表 componentId = `tableField_mn79jia6`
- 字段映射中：
  - `tableField_mn79jia6` → `billentry`（明细表本身）
  - 明细行内每个字段 → 各自映射（如 `textField_mn79ji9b` → `material_number`）

**触发后构造的金蝶 payload**（简化）：
```json
{
  "data": [{
    "org_number": "hnnl8888",
    "supplier_number": "SUP001",
    "billtype_number": "pm_PurOrderBill_STD_BT_S",
    "billentry": [
      {"material_number": "M001", "qty": 10, "price": 100},
      {"material_number": "M002", "qty": 5, "price": 200},
      {"material_number": "M003", "qty": 20, "price": 50}
    ]
  }]
}
```

### 7.6 场景 S-06: 同一 Scheme 触发多实例批量同步

**业务需求**：宜搭一次性提交多个 `formInstanceId`（如批量审批场景）。

**配置**：
- Scheme 不变
- 宜搭工作流配循环：每次 HTTP 连接器调用都带 `formInstanceIdList: [<单个id>]`
- 或一次性带多个 id

**触发后效果**：
- 中间件**逐个**处理每个 formInstanceId
- 任何一个失败 → 整体失败（返回 `error` 含具体哪个失败）
- `sync_logs` 表记录每次调用的 status

**幂等保护**（防止重复处理）：
- 同一 `(schemeId, formInstanceIdList)` 在 120s 内重复 → 返回首次响应
- 见 `app/services/sync_dedup.py`

### 7.7 场景 S-07: 1:N 字段映射（一个宜搭字段→多个金蝶字段）

**业务需求**：同一个宜搭"订单日期"字段要同时写到金蝶的"订单日期"和"交货日期"两个字段。

**当前限制**（Phase 9 P09-05 未落地）：
- `Schemes/Steps.tsx:68` TypeScript 仍是 `Record<string, string>` 1:1 类型
- UI 上每行只有一个目标字段输入框
- **必须手改 DB 的 `field_mapping` JSON 列**才能实现 1:N

**手改步骤**（推荐运维操作）：
```sql
-- 1. 找到目标 Scheme
SELECT id, name, field_mapping FROM schemes WHERE name LIKE '%采购%';

-- 2. 备份原值
UPDATE schemes SET field_mapping = json_set(field_mapping, '$."dateField_biztime"', json_array('biztime', 'deliverdate'))
WHERE id = '<scheme-id>';

-- 3. 验证
SELECT field_mapping FROM schemes WHERE id = '<scheme-id>';
```

**`WritebackRule` 的 1:N 走 UI**（已落地），不需要手改 DB。

详见第 9 章。

### 7.8 场景 S-08: 失败告警推送到钉钉群

**业务需求**：同步失败时自动推送钉钉群消息。

**配置**：
1. 创建钉钉群机器人：群设置 → 智能群助手 → 添加机器人 → 自定义
2. 复制 webhook URL 和签名 secret
3. 管理后台 → **告警设置** → 填入 webhook URL + secret → 启用
4. 点"**测试告警**" → 钉钉群应收到测试消息

**告警触发**：
- 同步失败或异常 → 5 分钟聚合窗口内同 schemeId 合并为一条告警
- 告警内容：失败原因、最近错误信息

详见第 11 章。

### 7.9 场景 S-09: 自定义常量字段

**业务需求**：组织编码、单据类型、创建人等不来自宜搭。

**配置**：在 Scheme/Step 的 `constant_fields` JSON 中配：

```json
{
  "org_number": "hnnl8888",
  "billtype_number": "pm_PurOrderBill_STD_BT_S",
  "creator": "yida-sync",
  "bizstatus": "A"
}
```

**优先级**（`step_executor.py:202-212`）：
- Scheme 级 `constant_fields` → Step 级 `constant_fields` → 硬编码默认
- Step 级同名键**覆盖** Scheme 级

### 7.10 场景 S-10: 调试技巧

**调试流程**：
1. **不要直接触发** → 先用"全流程测试"确认 payload 正确
2. **构造的金蝶 payload 没问题** → 再在宜搭工作流手动触发
3. **失败查 SyncLog** → `/admin/logs` → 看 `error_message` 和 `kingdee_response`
4. **金蝶侧报错** → 用"全流程测试"返回的 payload 复制到金蝶 OpenAPI 调试工具直接试

**关键调试字段**：
- `sync_logs.request_params`：完整入参
- `sync_logs.kingdee_response`：金蝶原始响应
- `sync_logs.error_message`：错误堆栈

---

## 第 8 章 字段类型转换（22 种宜搭组件）

### 8.1 22 种宜搭组件类型

`app/services/transform.py` 的 `TYPE_CONVERTERS` 注册了 22 种类型转换器。前端同步宜搭组件后按 `type` 字段匹配。

| 序号 | 宜搭组件类型 | Python 转换 | 适用场景 |
|---|---|---|---|
| 1 | `textField` / `input` | str | 文本输入 |
| 2 | `textArea` / `richText` | str | 多行文本 |
| 3 | `numberField` | float / Decimal | 数值 |
| 4 | `dateField` | str (YYYY-MM-DD) | 日期 |
| 5 | `dateTimeField` | str (ISO 8601) | 日期时间 |
| 6 | `selectField` / `radioField` | str (取 option.value) | 单选 |
| 7 | `multiSelectField` / `checkboxField` | list[str] | 多选 |
| 8 | `switch` | bool | 开关 |
| 9 | `associateField` | str | 关联表单 |
| 10 | `addressField` | dict | 地址 |
| 11 | `cascadeSelect` | str (取最后一级 value) | 级联 |
| 12 | `attachment` / `fileUpload` | list[dict] | 附件 |
| 13 | `image` | str (URL) | 图片 |
| 14 | `signature` | str (URL) | 签名 |
| 15 | `rating` | int | 评分 |
| 16 | `slider` | float | 滑块 |
| 17 | `serialNumber` | str | 流水号 |
| 18 | `employeeField` | str (userId) | 人员 |
| 19 | `departmentField` | str (deptId) | 部门 |
| 20 | `tableField` / `subform` | list[dict] | 子表/明细行 |
| 21 | `formRef` | str | 表单引用 |
| 22 | `custom` | str (原样) | 自定义 |

### 8.2 类型转换规则

- **空值跳过**：宜搭字段值为 `""`/`None`/`[]` → 转换后为 None → 拼 payload 时跳过
- **明细行构建**：`subform_component_id` 对应字段必须是 list（即使空 list 也保留金蝶 `billentry: []`）
- **日期格式**：金蝶 `biztime` 接受 `YYYY-MM-DD HH:MM:SS`；`dateField` 转换后补 `00:00:00`

### 8.3 常见类型映射示例

```json
// 宜搭侧原始数据
{
  "textField_supplier": "SUP001",
  "numberField_qty": 10.5,
  "dateField_biztime": "2026-06-08",
  "selectField_status": {"label": "已审批", "value": "approved"},
  "multiSelectField_tags": [{"label": "A", "value": "a"}, {"label": "B", "value": "b"}],
  "tableField_lines": [
    {"textField_mat": "M001", "numberField_qty": 5},
    {"textField_mat": "M002", "numberField_qty": 3}
  ]
}

// 转换后（发送到金蝶）
{
  "supplier_number": "SUP001",
  "qty": 10.5,
  "biztime": "2026-06-08 00:00:00",
  "status": "approved",
  "tags": ["a", "b"],
  "billentry": [
    {"material_number": "M001", "qty": 5},
    {"material_number": "M002", "qty": 3}
  ]
}
```

---

## 第 9 章 字段映射 1:1 与 1:N 进阶

### 9.1 1:1 形态（Phase 5–8）

```json
{
  "supplier_number": "textField_mn79ji9x",
  "biztime": "dateField_mn79ji9u"
}
```

**语义**：每个金蝶字段最多对应 1 个宜搭 componentId。

### 9.2 1:N 形态（Phase 9 目标）

```json
{
  "textField_mn79ji9x": ["supplier_number", "provider_number"],
  "dateField_mn79ji9u": ["biztime", "delivery_date"]
}
```

**语义**：每个宜搭 componentId 可对应 1..N 个目标字段；同一份值自动复制到所有目标。

### 9.3 当前代码接受度（2026-06-08）

| 层 | 1:1 | 1:N | 备注 |
|---|---|---|---|
| **DB 存储** | ✅ | ✅ | JSON 列无 schema 约束 |
| **Pydantic 输入** | ✅ | ✅ | `normalize_field_mapping()` 统一 wrap 为 list |
| **API 输出** | ✅ | ✅ | 始终 list 形态 |
| **`transform.apply_field_mapping`** | ✅ | ✅ | `targets: str \| list[str]` 双形态支持 |
| **`step_executor.resolve_references`** | ✅ | ✅ | list → 第一个非空元素 |
| **`webhook._build_form_data`** | ✅ | ✅ | list 展开为 `field`, `field_2`, `field_3` 后缀 |
| **`Steps.tsx` UI** | ✅ | ❌ | TypeScript 仍用 `Record<string, string>`；用户输入多目标需手工编辑 JSON |
| **`WritebackRules/List.tsx` UI** | ✅ | ✅ | 已实现 sub-table row UI（1 个源字段 + N 个目标 input） |
| **`Schemes/Mappings.tsx`** | N/A | N/A | 该页面已废弃，仅跳转到 steps |

### 9.4 如何在 Scheme 实现 1:N

**方法 A：DB 直改（临时）**
```bash
# 1. 备份
cp data/middleware.db data/middleware.db.bak

# 2. 改 JSON
sqlite3 data/middleware.db
sqlite> UPDATE schemes
        SET field_mapping = json_set(
            field_mapping,
            '$.dateField_mn79ji9u',
            json_array('biztime', 'delivery_date')
        )
        WHERE id = '<scheme-id>';

# 3. 验证
sqlite> SELECT field_mapping FROM schemes WHERE id = '<scheme-id>';
```

**方法 B：API 直调**
```bash
curl -X PUT https://<server>/admin/api/schemes/<id> \
  -H "Authorization: Bearer <jwt>" \
  -H "Content-Type: application/json" \
  -d '{
    "field_mapping": {
      "textField_mn79ji9x": ["supplier_number", "provider_number"],
      "dateField_mn79ji9u": ["biztime", "delivery_date"]
    }
  }'
```

**方法 C：等 Phase 9 P09-05 落地**（UI 直接支持 1:N）

### 9.5 1:N 在回写中的实际效果

`routers/yida_writeback.py:_build_form_data()` 是 Phase 9 1:N 的实际落地点。

**配置**：
```json
{
  "textField_approval_status": ["已审批", "审核通过", "APPROVED"]
}
```

**调用时构造的 formData**：
```json
{
  "textField_approval_status": "已审批",
  "textField_approval_status_2": "审核通过",
  "textField_approval_status_3": "APPROVED"
}
```

**效果**：宜搭侧 3 个**不同的 componentId**（必须在宜搭表单里手动建好后缀字段）都会被更新为不同值。

### 9.6 上限与边界

`MAX_TARGETS_PER_SOURCE = 50`（`app/admin/field_mapping_utils.py`）。单源字段最多 50 个目标字段。

---

# 第四部分：运营

## 第 10 章 监控与日志查询

### 10.1 同步日志（SyncLog）

**位置**：`/admin/logs`
**记录**：每次 Scheme 触发的同步操作（成功/失败/异常）
**字段**：
- `id`: 自增主键
- `scheme_id`: 关联方案
- `status`: `success` / `failed` / `error`
- `form_instance_ids`: 逗号分隔的 formInstanceIdList
- `request_params`: 完整入参快照
- `kingdee_response`: 金蝶 API 返回（成功时存 data，失败时存 result/error）
- `error_message`: 错误信息
- `duration_ms`: 同步总耗时
- `idempotency_key`: SHA256(schemeId + formInstanceIdList)
- `is_replay`: 是否被识别为幂等重放
- `created_at`: 时间

### 10.2 回写日志（WritebackLog）

**位置**：回写规则详情页 → "日志" tab
**记录**：每次 WritebackRule 触发的回写操作
**字段**：
- `id`: 自增主键
- `rule_id`: 关联规则
- `form_instance_id`: 被更新的宜搭表单实例 ID（提取失败时记 "unknown"）
- `updated_fields`: 实际发送的 field 字典（snapshot）
- `api_response`: 宜搭 API 返回值
- `status`: `success` / `failed` / `error`
- `triggered_at`: 时间

### 10.3 日志查询

#### 10.3.1 按方案过滤

`/admin/logs?scheme_id=<uuid>&status=failed&date_from=2026-06-01&date_to=2026-06-08&page=1&page_size=20`

#### 10.3.2 按状态过滤

- `success`：同步成功
- `failed`：业务错误（金蝶返回 401/422 等）
- `error`：未捕获异常（中间件 bug / 网络中断）

#### 10.3.3 时间范围

`date_from` 和 `date_to` 格式：`YYYY-MM-DD`

### 10.4 日志详情

点日志行的"查看"按钮 → 弹窗显示：
- 完整请求参数（JSON）
- 金蝶原始响应（JSON）
- 错误堆栈（error 状态时）
- 执行耗时

### 10.5 日志保留策略

- **当前**：无自动清理，长期保留
- **建议**：定期归档或清理，例如 `DELETE FROM sync_logs WHERE created_at < '2025-01-01'`

---

## 第 11 章 告警与通知（DingTalk）

### 11.1 配置 DingTalk 机器人

#### 11.1.1 创建机器人

1. 钉钉群 → 群设置 → 智能群助手 → 添加机器人 → 自定义
2. 机器人名字：宜搭-金蝶中间件
3. 安全设置：**勾选"加签"**（推荐，HMAC-SHA256）
4. 复制 webhook URL 和签名 secret

#### 11.1.2 在中间件配置

1. 管理后台 → **告警设置** (`/admin/settings/alerts`)
2. 填入：
   - **Webhook URL**：从钉钉群复制的 URL
   - **签名 Secret**：加签的 secret
   - **聚合窗口（分钟）**：默认 5（5 分钟内同 schemeId 的失败合并为一条告警）
   - **启用**：☑
3. 点"**测试告警**" → 钉钉群应收到测试消息

### 11.2 告警触发场景

| 场景 | 触发条件 | 告警内容 |
|---|---|---|
| 同步失败 | `SyncLog.status` 为 `failed` 或 `error` | 失败原因 + schemeId + formInstanceId + 时间 |
| 异常未捕获 | 任意未处理异常 | 异常堆栈 |

### 11.3 告警聚合窗口

- 默认 5 分钟（`alert_config.aggregation_window_minutes`）
- 5 分钟内**同 schemeId** 的多次失败 → **只发一条告警**（带计数）
- 5 分钟后下次失败 → 重新计数

### 11.4 告警签名算法

`app/admin/alerts.py:38-55`：
```
timestamp = current_unix_seconds
string_to_sign = f"{timestamp}\n{secret}"
hmac_code = hmac_sha256(string_to_sign.encode(), secret.encode()).digest()
sign = base64.urlsafe_b64encode(hmac_code).decode()
url += f"&timestamp={timestamp}&sign={sign}"
```

### 11.5 不发送告警的场景

- `alert_config.enabled = False`
- 同步成功（仅失败告警）
- 测试告警外的 dry-run 端点

### 11.6 告警故障排查

| 问题 | 原因 | 解决 |
|---|---|---|
| 测试告警收不到 | webhook URL 错 / 加签 secret 错 | 重新复制 |
| 告警收不到且测试通过 | 同步没失败过 | 故意触发一次失败 |
| 告警内容乱码 | 钉钉群编码问题 | 钉钉群设置中调整 |

---

## 第 12 章 故障排查

### 12.1 同步失败排查流程

按以下顺序逐步排查：

```
1. 健康检查
   └─ curl https://<server>/health
       └─ 200 OK → 继续
       └─ 失败 → 服务挂了，重启

2. Scheme 是否启用
   └─ /admin/schemes 列表查看 is_active
       └─ 启用 → 继续
       └─ 停用 → 启用

3. 干跑测试
   └─ /admin/schemes/{id}/steps → 全流程测试
       └─ payload 构造正确 → 继续
       └─ payload 有问题 → 检查字段映射

4. 看 SyncLog 错误
   └─ /admin/logs 找最新 failed/error 记录
       └─ 看 error_message
       └─ 看 kingdee_response（如果是金蝶错误）

5. 检查凭证
   └─ .env 中 API_KEY / DINGTALK_* / KINGDEE_* 是否正确
       └─ 用 curl 直接测试
```

### 12.2 常见错误码

| 错误 | 原因 | 解决 |
|---|---|---|
| **401 Unauthorized** | X-API-Key 错 | 检查 .env `API_KEY` |
| **401 from 金蝶** | 金蝶 token 失效 | 等 10 分钟自动刷新；或重启服务 |
| **422 from 中间件** | 入参 Pydantic 校验失败 | 检查 `schemeId`/`formInstanceIdList` |
| **404 Scheme not found** | Scheme ID 错或停用 | 检查 `/admin/schemes` |
| **500 from 金蝶** | 金蝶服务端错误 | 重试 / 联系金蝶 |
| **Timeout** | 金蝶响应慢 | 调大 `timeout_seconds` |
| **Empty billentry** | 明细表 componentId 错 | 检查 `subform_component_id` |
| **field not found in KingdeeFieldCatalog** | 字段名错 | 检查拼写，对照金蝶 API 文档 |

### 12.3 关键日志事件

`structlog` 输出的 JSON 日志中以下事件名对运维排查有用：

| 事件名 | 含义 |
|---|---|
| `yida_batchget_request/success/error` | 宜搭数据拉取 |
| `kingdee_api_call/success/failed` | 金蝶 API 调用 |
| `kingdee_token_refreshed/expired_retry` | 金蝶 token 生命周期 |
| `kingdee_token_fetch_failed` | 金蝶 OAuth 失败 |
| `dingtalk_token_refreshed/fetch_failed` | 钉钉 token 生命周期 |
| `step_execute_start/api_result/webhook_trigger` | Step 执行 |
| `step_chain_step_done` | Step 链进度 |
| `step_payload_built` | 构造的 payload（INFO 级别全量打印） |
| `step_response_mapping` | 响应字段提取 |
| `webhook_identifiers/routed/processed_successfully` | 金蝶 webhook 处理 |
| `webhook_form_instance_not_found_in_db` | 找不到 formInstanceId |
| `webhook_skipped_not_api_created` | 非 API 创建的订单被跳过 |
| `yida_writeback_received` | 宜搭审批 callback 接收 |
| `yida_writeback_extract_debug` | formInstanceId 提取调试 |
| `sync_dedup_duplicate_detected` | 同步去重命中 |
| `sync_purchase_order_start/done/error` | 同步生命周期 |
| `database_init_start/seeded_admin/seeded_alert_config` | 启动初始化 |

### 12.4 性能与超时

| 调优点 | 配置 | 默认 |
|---|---|---|
| 单步超时 | `SchemeStep.timeout_seconds` | 30 |
| 单步重试 | `SchemeStep.retry_count` | 3 |
| JWT 有效期 | `JWT_EXPIRE_MINUTES` | 480（8h） |
| 同步去重窗口 | `SYNC_DEDUP_WINDOW_SECONDS` | 120 |
| 告警聚合窗口 | `alert_config.aggregation_window_minutes` | 5 |

**性能基准**：
- 单条同步：~500ms（不含金蝶响应）
- 单 Step 调金蝶：~1-3s（视金蝶响应）
- 10 条明细行：~1.5s
- 100 条明细行：~3-5s（注意金蝶 payload 大小限制）

### 12.5 同步去重机制

`app/services/sync_dedup.py` 实现**进程内 in-memory 去重**：
- Key: `SHA256(schemeId + formInstanceIdList)`
- 窗口：120s（`SYNC_DEDUP_WINDOW_SECONDS`）
- 命中：返回首次响应，不重复执行

**限制**：
- 多 worker / 多实例部署时去重失效（每个进程独立的内存）
- 重启服务后缓存清空
- 仅适合**单进程部署**（当前部署假设）

**如果需要跨进程去重**：使用 `idempotency_records` 表（已建但未启用）。需要把 `routers/api.py` 中的 `sync_dedup.check_sync_dedup` 替换为 `idempotency.get_or_create`。

### 12.6 数据库锁定问题

**SQLite 限制**：单写多读。并发写会锁等待。

**如果高并发**：
- 切换到 PostgreSQL（修改 `DATABASE_URL`）
- 修改 `app/db/base.py` 适配

### 12.7 金蝶 token 自动刷新

- 金蝶 access_token 有效期 **2 小时**（7200 秒）
- 中间件**提前 10 分钟**被动刷新
- 401 响应**强制刷新一次**重试

**如果 token 反复失效**：
- 检查 `KINGDEE_APP_ID` / `KINGDEE_APP_SECRET` 是否正确
- 检查金蝶账号是否被禁用
- 查看日志 `kingdee_token_fetch_failed`

### 12.8 金蝶 webhook 验签问题

**症状**：金蝶 BOS 配置 webhook 后中间件不响应。

**排查**：
1. 检查 `.env` 中 `KINGDEE_WEBHOOK_SECRET` 是否配置
2. 检查金蝶 BOS 端 webhook 配置的签名密钥是否一致
3. 查日志 `kingdee_webhook_signature_invalid`（如果有此事件）
4. 临时禁用验签：把 `KINGDEE_WEBHOOK_SECRET` 留空（**仅调试用**）

### 12.9 同步循环问题

**症状**：宜搭工作流 → 中间件 → 金蝶 → 写回宜搭 → 又触发工作流 → 死循环。

**防护**：
- `sync_dedup` 120s 窗口内同 schemeId+formInstanceIdList 不重复执行
- 写回宜搭时**不触发** Scheme 同步（写回走独立 webhook 入口）

**如果出现循环**：
- 缩短 `SYNC_DEDUP_WINDOW_SECONDS`（如 60）
- 在宜搭工作流条件判断：只处理"状态为 X"的事件

### 12.10 紧急操作

#### 12.10.1 停止所有同步

```bash
sudo systemctl stop yida-kingdee
```

或：把 Scheme 的 `is_active` 设为 False（不影响已有请求）

#### 12.10.2 重置管理员密码

```bash
python -c "
import asyncio
from sqlalchemy import update
from app.db.base import async_session
from app.db.models import AdminUser
from app.auth.auth import get_password_hash

async def reset():
    async with async_session() as s:
        await s.execute(
            update(AdminUser)
            .where(AdminUser.username == 'admin')
            .values(hashed_password=get_password_hash('NewP@ssw0rd!'), must_change_password=True)
        )
        await s.commit()
asyncio.run(reset())
"
```

#### 12.10.3 清理旧日志

```sql
-- 保留最近 90 天
DELETE FROM sync_logs WHERE created_at < datetime('now', '-90 days');
DELETE FROM writeback_logs WHERE triggered_at < datetime('now', '-90 days');
```

#### 12.10.4 回滚迁移

```bash
alembic downgrade -1
# 警告：可能丢失数据
```

---

# 第五部分：参考

## 第 13 章 API 速查

### 13.1 运行时 API（`/api/`，`X-API-Key` 鉴权）

| Method | Path | 用途 |
|---|---|---|
| POST | `/api/purchase-order/sync` | 宜搭→金蝶 同步入口 |
| GET | `/health` | 健康检查 |

### 13.2 运行时 API（`/api/`，无鉴权 / 自定义鉴权）

| Method | Path | 鉴权 | 用途 |
|---|---|---|---|
| POST | `/api/kingdee/webhook` | HMAC-SHA256 | 金蝶 BOS 事件回调 |
| POST | `/api/yida-writeback/webhook/{token}` | URL token 唯一 | 宜搭审批通过 callback |

### 13.3 Admin API（`/admin/api/`，JWT 鉴权）

#### 13.3.1 认证

| Method | Path | 用途 |
|---|---|---|
| POST | `/admin/api/login` | 管理员登录 |
| POST | `/admin/api/change-password` | 改密 |

#### 13.3.2 方案管理

| Method | Path | 用途 |
|---|---|---|
| GET | `/admin/api/schemes` | 方案列表 |
| POST | `/admin/api/schemes` | 新建方案 |
| GET | `/admin/api/schemes/{id}` | 方案详情 |
| PUT | `/admin/api/schemes/{id}` | 更新方案 |
| DELETE | `/admin/api/schemes/{id}` | 删除方案（硬删） |
| POST | `/admin/api/schemes/{id}/sync-components` | 拉取宜搭组件 |
| GET | `/admin/api/schemes/{id}/components` | 读组件缓存 |
| GET | `/admin/api/schemes/{id}/steps` | 步骤列表 |
| PUT | `/admin/api/schemes/{id}/steps` | 批量保存步骤 |
| POST | `/admin/api/schemes/{id}/preview-mapping` | 单步 dry-run |
| POST | `/admin/api/schemes/{id}/test-flow` | 全链 dry-run |
| GET | `/admin/api/kingdee-fields` | 字段字典 |

#### 13.3.3 回写规则

| Method | Path | 用途 |
|---|---|---|
| GET | `/admin/api/writeback-rules` | 规则列表 |
| POST | `/admin/api/writeback-rules` | 新建规则 |
| GET | `/admin/api/writeback-rules/{id}` | 规则详情 |
| PUT | `/admin/api/writeback-rules/{id}` | 更新规则 |
| DELETE | `/admin/api/writeback-rules/{id}` | 软删除 |
| GET | `/admin/api/writeback-rules/{id}/logs` | 回写日志 |
| POST | `/admin/api/writeback-rules/{id}/sync-components` | 拉取宜搭组件 |
| GET | `/admin/api/writeback-rules/{id}/components` | 读组件缓存 |

#### 13.3.4 日志 / 仪表盘 / 告警

| Method | Path | 用途 |
|---|---|---|
| GET | `/admin/api/logs?scheme_id=&status=&date_from=&date_to=&page=&page_size=` | 同步日志 |
| GET | `/admin/api/logs/{id}` | 单条日志详情 |
| GET | `/admin/api/dashboard` | 仪表盘统计 |
| GET | `/admin/api/alerts/config` | 告警配置 |
| PUT | `/admin/api/alerts/config` | 告警配置 upsert |
| POST | `/admin/api/alerts/test` | 测试告警 webhook |

### 13.4 OpenAPI 文档

FastAPI 启动后 `https://<server>/docs` 暴露完整 OpenAPI 3 文档（含上述所有接口）。`redoc_url=None` 关闭了 ReDoc。

### 13.5 典型 Pydantic 形状

#### POST /api/purchase-order/sync

请求：
```json
{
  "schemeId": "uuid-of-scheme",
  "formInstanceIdList": ["FID-001", "FID-002"]
}
```

（注：`appType`/`formUuid`/`systemToken`/`userId` 已**不再从请求体读**——全部从 Scheme 取）

响应（成功）：
```json
{
  "success": true,
  "error": null,
  "data": { "data": [...Kingdee raw result...] }
}
```

响应（失败）：
```json
{ "success": false, "error": "步骤 '提交金蝶' failed: HTTP 500: ...", "data": null }
```

#### POST /admin/api/writeback-rules

请求：
```json
{
  "name": "采购订单审批通过回写",
  "yida_app_type": "APP_XXXX",
  "yida_form_uuid": "FORM-XXXX",
  "yida_system_token": "st-xxxx",
  "yida_user_id": "user-xxxx",
  "is_active": true,
  "field_mapping_json": {
    "textField_status": ["已审批"],
    "dateField_approved_at": ["已审批"]
  }
}
```

#### POST /api/yida-writeback/webhook/{token}

请求（来自宜搭审批连接器）：
```json
{
  "formInstanceIdList": ["FID-001"],
  "eventData": { "formUuid": "FORM-XXXX" }
}
```

响应：
```json
{ "success": true, "formInstanceId": "FID-001", "result": true }
```

---

## 第 14 章 附录

### 14.1 关键文件速查

| 关注点 | 文件 |
|---|---|
| 入口与中间件挂载 | `app/main.py` |
| 全局配置 | `app/core/config.py` |
| ORM 模型 | `app/db/models.py` |
| 数据库 seed | `app/db/seed.py` |
| 启动初始化 | `app/main.py:lifespan` → `app/db/seed.py:init_database` |
| 运行时同步入口 | `app/routers/api.py` |
| 写回入口（金蝶→宜搭） | `app/routers/webhook.py` + `app/services/webhook_service.py` |
| 写回入口（宜搭审批→宜搭） | `app/routers/yida_writeback.py` |
| 字段映射核心 | `app/services/transform.py` |
| 多步骤链执行 | `app/services/step_executor.py` |
| 宜搭 API 客户端 | `app/services/yida_service.py` |
| 金蝶 API 客户端 | `app/services/kingdee_service.py` |
| 同步去重 | `app/services/sync_dedup.py` |
| 告警发送 | `app/services/alert_service.py` |
| 鉴权（API Key / JWT / Webhook HMAC） | `app/auth/api_key.py`, `app/auth/auth.py`, `app/auth/webhook.py` |
| Admin CRUD | `app/admin/schemes.py`, `app/admin/writeback_rules.py`, `app/admin/sync_logs.py`, `app/admin/dashboard.py`, `app/admin/alerts.py` |
| 1:N normalizer | `app/admin/field_mapping_utils.py` |
| Alembic 迁移 | `alembic/versions/` |
| 前端方案管理 | `app/frontend/src/pages/Schemes/{List,Create,Steps}.tsx` |
| 前端回写规则 | `app/frontend/src/pages/WritebackRules/List.tsx` |
| 前端 API 客户端 | `app/frontend/src/services/api.ts` |

### 14.2 关键日志事件

| 事件名 | 含义 |
|---|---|
| `yida_batchget_request/success/error` | 宜搭数据拉取 |
| `kingdee_api_call/success/failed` | 金蝶 API 调用 |
| `kingdee_token_refreshed/expired_retry` | 金蝶 token 生命周期 |
| `kingdee_token_fetch_failed` | 金蝶 OAuth 失败 |
| `dingtalk_token_refreshed/fetch_failed` | 钉钉 token 生命周期 |
| `step_execute_start/api_result/webhook_trigger` | Step 执行 |
| `step_chain_step_done` | Step 链进度 |
| `step_payload_built` | 构造的 payload（INFO 级别全量打印） |
| `step_response_mapping` | 响应字段提取 |
| `webhook_identifiers/routed/processed_successfully` | 金蝶 webhook 处理 |
| `webhook_form_instance_not_found_in_db` | 找不到 formInstanceId |
| `webhook_skipped_not_api_created` | 非 API 创建的订单被跳过 |
| `yida_writeback_received` | 宜搭审批 callback 接收 |
| `yida_writeback_extract_debug` | formInstanceId 提取调试 |
| `sync_dedup_duplicate_detected` | 同步去重命中 |
| `sync_purchase_order_start/done/error` | 同步生命周期 |
| `database_init_start/seeded_admin/seeded_alert_config` | 启动初始化 |

### 14.3 数据库表关系图

```
┌─────────────────┐  1:N (cascade delete)  ┌─────────────────────┐
│     schemes     │ ─────────────────────► │    scheme_steps     │
│  - id (UUID)    │                        │  - id (UUID)        │
│  - name         │                        │  - scheme_id (FK)   │
│  - yida_*       │                        │  - step_order       │
│  - field_mapping│                        │  - trigger_type     │
│  - constant_*   │                        │  - target_type      │
│  - form_components │                      │  - target_api_path  │
│  - subform_id   │                        │  - field_mapping    │
└─────────────────┘                        │  - response_mapping │
        │                                  │  - retry/timeout   │
        │ 1:N (no cascade)                 └─────────────────────┘
        ▼
┌─────────────────┐                        ┌─────────────────────┐
│   sync_logs     │  (独立)                 │ writeback_rules     │
│  - id (auto)    │                        │  - id (UUID)        │
│  - scheme_id FK │                        │  - yida_*           │
│  - status       │                        │  - webhook_token ⨯  │
│  - request_*    │                        │  - field_mapping    │
│  - kingdee_*    │                        │  - is_active        │
│  - error_msg    │                        └─────────────────────┘
│  - duration_ms  │                                │ 1:N (cascade)
│  - created_at   │                                ▼
└─────────────────┘                        ┌─────────────────────┐
                                           │  writeback_logs     │
┌─────────────────────┐                    │  - id (auto)        │
│ kingdee_field_      │ (无 FK, 只读参考)   │  - rule_id (FK)     │
│     catalog         │                    │  - form_instance_id │
│  - field_name (UQ)  │                    │  - updated_fields   │
│  - category         │                    │  - api_response     │
│  - is_required      │                    │  - status           │
└─────────────────────┘                    │  - triggered_at     │
                                           └─────────────────────┘

┌─────────────────────┐   ┌──────────────────────┐   ┌──────────────────────────┐
│    admin_users      │   │   alert_config (id=1) │   │ idempotency_records      │
│  - username (UQ)    │   │  - webhook_url        │   │  - id (SHA256)           │
│  - hashed_password  │   │  - secret             │   │  - scheme_id             │
│  - must_change_pwd  │   │  - enabled            │   │  - response_data         │
└─────────────────────┘   │  - agg_window_minutes │   │  - expires_at (TTL 24h)  │
                          └──────────────────────┘   └──────────────────────────┘
                                                              (当前代码未使用)
```

### 14.4 金蝶字段 seed（29 行）

启动时自动种入 `kingdee_field_catalog`，仅在表为空时插入。

**Header 字段（15 个）**：
- `org_number` - 组织编码
- `billtype_number` - 单据类型编号
- `supplier_number` - 供应商编码
- `biztime` - 订单日期
- `ownertype_id` - 采购组织
- `creator` - 创建人
- `creatorid` - 创建人 ID
- `billstatus` - 单据状态
- `auditor` - 审核人
- `audittime` - 审核时间
- `modifytime` - 修改时间
- `createtime` - 创建时间
- `biztype` - 业务类型
- `bizbillno` - 业务单据号
- `currency_number` - 币别

**Entry 字段（14 个）**：
- `material_number` - 物料编码
- `material_name` - 物料名称
- `qty` - 数量
- `price` - 单价
- `amount` - 金额
- `taxrate` - 税率
- `taxprice` - 含税单价
- `taxamount` - 税额
- `unit_number` - 单位
- `entry_biztime` - 业务日期
- `deliverdate` - 交货日期
- `discounttype` - 折扣类型
- `linetype_number` - 行类型
- `ownertype` - 货主类型

### 14.5 词汇表

| 词汇 | 含义 |
|---|---|
| 宜搭 | 钉钉低代码平台（也叫"宜搭"） |
| 金蝶 K3 Cloud | 金蝶云 ERP 产品（采购订单、销售订单等） |
| appType | 宜搭应用编码 |
| formUuid | 宜搭表单 UUID |
| systemToken | 宜搭应用系统 Token（API 调用凭证） |
| formInstanceId | 宜搭表单实例 ID（一行数据） |
| componentId | 宜搭字段组件 ID（如 `textField_xxx`） |
| HMAC-SHA256 | 哈希消息认证码（用于金蝶 webhook 验签） |
| JWT | JSON Web Token（管理后台会话） |
| billentry | 金蝶单据的明细行数组字段名（约定） |
| target_api_path | 金蝶 API 相对路径 |
| dry-run | 不实际执行副作用的测试 |
| 幂等 | 同一请求多次执行结果一致（这里用 SHA256 去重） |

### 14.6 版本变更日志

| Phase | 关键变更 |
|---|---|
| **1** | 项目骨架、`.env` 加载、structlog |
| **2** | 3 个 token 管理器：Kingdee / DingTalk / X-API-Key |
| **3** | 硬编码 `transform.py`、硬编码 `/api/purchase-order/sync` 入参 |
| **4** | Systemd + Nginx 部署、HTTPS |
| **5** | **引入 `Scheme` ORM**、Pydantic SyncPurchaseOrderRequest 加 `schemeId`、5 张新表、admin API + JWT、SPA 前端、dingtalk 告警 + 24h idempotency 表（实际未用） |
| **6** | **新增 `SchemeStep` + `KingdeeFieldCatalog`**、组件同步、`TYPE_CONVERTERS` 22 个类型转换、`step_executor` 链式执行、UI 双栏字段映射、4 种 trigger/target 组合 |
| **7** | **Kingdee API 路径从 Scheme 下放到 SchemeStep**（`target_api_path`）；Scheme 简化为只管宜搭；移除自动写回；前端 Create.tsx 简化 |
| **8** | **新增 `WritebackRule` + `WritebackLog`**、独立于 Scheme 的回写流程、token 化 webhook URL、软删除、组件同步 |
| **9.1** | `normalize_field_mapping` helper；4 个 Pydantic schema 校验规范化；`MAX_TARGETS_PER_SOURCE=50` |
| **9.2** | `transform.apply_field_mapping` 支持 list；`step_executor.resolve_references` 处理 list；`webhook._build_form_data` 支持 list |
| **9.3** | Alembic migration 包装 1:1 → 1:N |
| **9.4** | `WritebackRules/List.tsx` 1:N sub-table row UI（已落地） |
| **9.5** | `Schemes/Steps.tsx` 1:N UI（**未落地**） |
| **9.6** | 1:N 端到端集成测试（**未落地**） |

### 14.7 已知问题与限制

1. **`Steps.tsx` UI 仍是 1:1**：无法在 UI 直接配 Scheme 1:N 字段映射（Phase 9 P09-05 未落地）。需手改 DB
2. **`IdempotencyRecord` 表未在主路径使用**：去重走进程内 `sync_dedup`（120s 窗口）
3. **`Schemes/Mappings.tsx` 路由是 redirect 残桩**：访问会跳 `/steps`，但前端 `services/api.ts:49-50` 仍有 `getMappings/updateMappings` 占位（调用会 404）
4. **同步去重是进程内 in-memory**：多 worker / 多实例部署时去重失效，**仅适合单进程部署**
5. **`KingdeeFieldCatalog` 是只读参考数据**：所有 update/delete 由运维手工完成
6. **金蝶 webhook 验签仅在 `x_kd_signature` 头存在时**才校验；金蝶若不带签名头则直接放行——金蝶配置 webhook 时务必配签名密钥
7. **`Schemes/SchemeStep` Step 编辑不在 Scheme 创建页**：必须进 Steps 页配（历史设计）

### 14.8 推荐阅读

- 项目立项书：`项目立项与技术方案.md`
- 宜搭接口文档：`宜搭接口文档/`
- 金蝶接口文档：`金蝶接口文档/`
- 现有技术研究文档：`.planning/notes/configuration-system.md`（更细的代码级参考）
- Phase 9 待完成项：`.planning/phases/09-one-to-many-field-mapping/09-RESEARCH.md`

---

**文档版本**: v1.0
**生成时间**: 2026-06-08
**下次更新建议**: Phase 9 (5–6) 完成后重写 §9 "1:1 vs 1:N 现状" 和 §14.7 "已知问题"

如有疑问或需要补充场景，请联系项目维护者。
