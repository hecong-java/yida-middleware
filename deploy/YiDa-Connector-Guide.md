# 宜搭 HTTP 连接器配置指南 -- YiDa-Kingdee 中间件联调

本文档指导如何在宜搭平台配置 HTTP 连接器，触发中间件完成采购订单同步。

---

## 1. 连接器基本配置

在宜搭集成自动化中新建 HTTP 连接器，按以下表格填写配置：

| 配置项 | 值 | 说明 |
|--------|-----|------|
| 域名 (Domain) | `123.207.74.28` | 不带协议前缀，不带尾部斜杠 |
| 请求协议 | `HTTP` | Demo阶段使用HTTP |
| 请求方法 | `POST` | |
| 路径 (Path) | `/api/purchase-order/sync` | |
| 认证方式 | API Key | 选择"API密钥"认证 |
| Header名称 | `X-API-Key` | |
| Header值 | (从服务器.env中的API_KEY复制) | 咨询服务器管理员获取 |

> **重要提醒：** 域名字段严禁填写 `http://123.207.74.28` 或 `123.207.74.28/`。
> 只填纯IP地址：`123.207.74.28`。带了协议头或尾部斜杠会导致请求URL拼接错误。

---

## 2. 请求体模板 (Request Body)

连接器"执行动作"的 Body 配置中，粘贴以下 JSON 模板：

```json
{
    "appType": "APP_XXXXXXXX",
    "formUuid": "FORM-XXXXXXXXXXXXXXXX",
    "formInstanceIdList": "${instanceId1},${instanceId2}",
    "systemToken": "XXXXXXXXXXXXXXXX",
    "userId": "user_id_here"
}
```

**字段说明：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `appType` | string | 是 | 宜搭应用编码，例如 `APP_X8XXXXXX` |
| `formUuid` | string | 是 | 宜搭表单唯一标识，例如 `FORM-XXXXXXXXXXXXXXXX` |
| `formInstanceIdList` | string | 是 | 表单实例ID，逗号分隔，例如 `"id1,id2,id3"`。可填1-100个ID |
| `systemToken` | string | 是 | 宜搭应用系统令牌（在应用设置中获取） |
| `userId` | string | 是 | 操作人userId（宜搭平台用户的userId） |

> **注意：** `formInstanceIdList` 是逗号分隔的字符串，不是数组。多个实例ID用英文逗号连接，例如 `"FINST-ABC123,FINST-DEF456"`。

---

## 3. 验证成功标准

按以下步骤验证端到端流程是否正常：

**Step 1：宜搭连接器成功发送请求**
- 宜搭集成自动化显示请求发送成功（返回状态码200）
- 如果连接失败，参考第4节排查

**Step 2：中间件返回同步结果**
- 响应体包含 `{"success": true, "data": {...}}`
- 如果返回 `success: false`，检查 `error` 字段的错误信息

**Step 3：金蝶采购订单创建成功**
- 响应 `data` 中包含金蝶返回的订单号等信息
- 可在金蝶K3 Cloud中查看对应采购订单

---

## 4. 常见错误排查

| 错误现象 | 可能原因 | 排查方法 |
|----------|----------|----------|
| 连接超时 | Nginx未启动或端口未开放 | `systemctl status nginx` + 检查云服务器安全组端口80 |
| 401 Unauthorized | X-API-Key不匹配 | 检查宜搭连接器Header值是否与服务器.env中API_KEY一致 |
| 422 Validation Error | 请求体字段缺失或格式错误 | 确认请求体包含全部5个必需字段，且`formInstanceIdList`为逗号分隔字符串 |
| 500 Internal Error | 金蝶API调用失败 | 查看 `journalctl -u yida-kingdee -n 50` 和 `/var/log/yida-kingdee/app.log` |
| Connection Refused | Uvicorn未运行 | `systemctl status yida-kingdee`，如未运行：`sudo systemctl start yida-kingdee` |
| 返回"连接器域名格式错误" | 域名带了http://前缀或/后缀 | 域名字段只填 `123.207.74.28`，不含协议和斜杠 |
| 宜搭触发但无响应 | 安全组未放行80端口 | 在云服务器控制台检查安全组入站规则，确认80端口已放行 |

---

## 5. 服务器部署步骤摘要

完整部署流程快速参考：

```bash
# 1. SSH到服务器
ssh ubuntu@123.207.74.28

# 2. 克隆代码到部署目录
cd /opt
sudo git clone <your-repo-url> yida-kingdee-middleware

# 3. 运行安装脚本（安装系统依赖、创建目录、安装服务配置）
cd /opt/yida-kingdee-middleware
sudo bash deploy/setup.sh

# 4. 创建.env配置文件
sudo cp .env.example .env
sudo nano .env
# 填入真实值：API_KEY、金蝶凭证、钉钉凭证

# 5. 创建Python虚拟环境并安装依赖
sudo python3 -m venv /opt/yida-kingdee-middleware/venv
sudo /opt/yida-kingdee-middleware/venv/bin/pip install -e /opt/yida-kingdee-middleware

# 6. 设置文件权限
sudo chown -R www-data:www-data /opt/yida-kingdee-middleware
sudo chmod 600 /opt/yida-kingdee-middleware/.env

# 7. 配置Nginx
sudo cp deploy/nginx.conf /etc/nginx/sites-available/yida-kingdee
sudo ln -sf /etc/nginx/sites-available/yida-kingdee /etc/nginx/sites-enabled/yida-kingdee
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx

# 8. 启动中间件服务
sudo systemctl start yida-kingdee

# 9. 验证服务运行
curl http://127.0.0.1:8000/health          # 本地健康检查
curl http://123.207.74.28/health            # 通过Nginx检查

# 10. 检查日志
journalctl -u yida-kingdee -n 10            # systemd日志
tail /var/log/yida-kingdee/app.log          # 文件日志
```

---

*文档版本：1.0*
*最后更新：2026-04-23*
*适用环境：Demo阶段（HTTP，无域名）*
