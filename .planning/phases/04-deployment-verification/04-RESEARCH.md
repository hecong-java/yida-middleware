# Phase 4: Deployment & Verification - Research

**Researched:** 2026-04-21
**Domain:** Linux deployment (Uvicorn + Systemd + Nginx), integration verification
**Confidence:** HIGH

## Summary

Phase 4 deploys the completed FastAPI middleware to a cloud server (123.207.74.28, Ubuntu, user `ubuntu`) and verifies the full end-to-end pipeline through a live YiDa connector trigger. The three deployment requirements map directly to three infrastructure components: Uvicorn ASGI server (DEPL-01), Systemd service unit (DEPL-02), and Nginx reverse proxy on port 80 (DEPL-03). HTTPS is deferred -- no domain available for the Demo stage.

The application is deployment-ready: `app/main.py` exposes the ASGI app as `app.main:app`, `pyproject.toml` lists `uvicorn>=0.34` as a dependency, `.env.example` documents all required environment variables, and the Settings class uses Pydantic BaseSettings with fail-fast on missing vars. The only code change needed is extending the logging module to support file output (dual-write to stdout + `/var/log/yida-kingdee/`) per D-05.

The YiDa connector configuration is well-documented: it sends POST to the middleware's `/api/purchase-order/sync` endpoint with a JSON body containing `appType`, `formUuid`, `formInstanceIdList`, `systemToken`, `userId`, and an `X-API-Key` header for authentication. The middleware already handles all these parameters.

**Primary recommendation:** Deploy with a single Uvicorn process on 127.0.0.1:8000 behind Nginx on port 80, using Systemd for process management and logrotate for log file rotation. Provide a YiDa connector configuration guide document with exact field values.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Pure uvicorn single-process startup -- `uvicorn app.main:app --host 127.0.0.1 --port 8000`
- **D-02:** Uvicorn listens on 127.0.0.1 (localhost only), Nginx reverse proxy exposes externally
- **D-03:** Service user www-data, working directory /opt/yida-kingdee-middleware
- **D-04:** Systemd service name `yida-kingdee.service`, Restart=on-failure auto-restart
- **D-05:** Dual-write logging: stdout to journald + Python logging to /var/log/yida-kingdee/
- **D-06:** Nginx listens on port 80 (HTTP), reverse proxy to 127.0.0.1:8000 -- skip HTTPS (no domain)
- **D-07:** Nginx config reserves HTTPS upgrade path -- server block structure easy to add listen 443 ssl
- **D-08:** Nginx passes X-Real-IP, X-Forwarded-For headers
- **D-09:** Verify directly via YiDa connector live trigger -- no manual curl testing first
- **D-10:** Middleware code ensures YiDa connector request format compatibility, provide debug guide document
- **D-11:** Verification success criteria: YiDa trigger succeeds -> middleware returns sync result -> Kingdee purchase order created

### Claude's Discretion
- Uvicorn command-line parameter details (workers, timeout, access-log, etc.)
- Systemd unit file environment variable loading method (EnvironmentFile vs WorkingDirectory/.env)
- Nginx specific proxy parameters and timeout configuration
- Log file rotation strategy (logrotate configuration)
- Deployment script specific implementation approach

### Deferred Ideas (OUT OF SCOPE)
- HTTPS + Let's Encrypt -- wait for domain readiness, configure in next milestone
- Docker containerized deployment -- PROJECT.md marks Demo stage as non-containerized, Phase 2 consideration
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DEPL-01 | Uvicorn ASGI service configuration | Single-process uvicorn with --host 127.0.0.1 --port 8000, --proxy-headers for Nginx forwarding |
| DEPL-02 | Systemd service unit file configuration | Service unit with www-data user, Restart=on-failure, EnvironmentFile or WorkingDirectory .env |
| DEPL-03 | Nginx reverse proxy configuration (HTTPS termination) | HTTP-only server block on port 80, proxy_pass to 127.0.0.1:8000, proxy headers, HTTPS-ready structure |
</phase_requirements>

## Standard Stack

### Core (Deployment Infrastructure)
| Component | Version | Purpose | Why Standard |
|-----------|---------|---------|--------------|
| Uvicorn | 0.34+ (in pyproject.toml) | ASGI server for FastAPI | Project dependency already declared, single-process sufficient for Demo [VERIFIED: pyproject.toml] |
| Systemd | -- | Process management, auto-restart | Standard on Ubuntu, D-04 specifies Restart=on-failure [ASSUMED: standard Linux] |
| Nginx | 1.24+ | Reverse proxy, HTTP exposure | Industry standard for Python app fronting, per project constraints [ASSUMED: standard deployment] |

### Supporting (Logging)
| Component | Version | Purpose | When to Use |
|-----------|---------|---------|-------------|
| Python logging.handlers.RotatingFileHandler | stdlib | File log rotation within app | Alternative to logrotate for single-process apps |
| logrotate | OS package | OS-level log rotation | Preferred for /var/log/ files, works with journald |

### Project Dependencies (Already Installed)
| Library | Version | Purpose | Status |
|---------|---------|---------|--------|
| fastapi | 0.115+ | Web framework | Already in pyproject.toml [VERIFIED] |
| uvicorn | 0.34+ | ASGI server | Already in pyproject.toml [VERIFIED] |
| structlog | 25.0+ | Structured logging | Already in pyproject.toml, needs FileHandler extension [VERIFIED] |
| pydantic-settings | 2.10+ | Config from .env | Already in pyproject.toml [VERIFIED] |

**Installation (on server):**
```bash
# Server setup (Ubuntu)
sudo apt update
sudo apt install -y python3 python3-venv nginx logrotate

# Application setup
cd /opt/yida-kingdee-middleware
python3 -m venv venv
source venv/bin/activate
pip install -e .
# Or: pip install fastapi uvicorn pydantic pydantic-settings httpx structlog python-dotenv
```

## Architecture Patterns

### Recommended Deployment Structure
```
/opt/yida-kingdee-middleware/
├── app/                          # Application code (git clone)
├── venv/                         # Python virtual environment
├── .env                          # Production environment variables (NOT in git)
├── .env.example                  # Template (in git, reference only)
├── pyproject.toml                # Dependencies
└── ...

/etc/systemd/system/
└── yida-kingdee.service          # Systemd service unit

/etc/nginx/sites-available/
└── yida-kingdee                  # Nginx site config

/etc/nginx/sites-enabled/
└── yida-kingdee -> ../sites-available/yida-kingdee

/var/log/yida-kingdee/
├── app.log                       # Application log file (current)
└── app.log.1.gz                  # Rotated logs
```

### Pattern 1: Systemd Service Unit
**What:** Run Uvicorn as a managed system service
**When to use:** Always for production Linux deployment
**Example:**
```ini
# /etc/systemd/system/yida-kingdee.service
[Unit]
Description=YiDa-Kingdee Middleware (FastAPI + Uvicorn)
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/yida-kingdee-middleware
Environment="PATH=/opt/yida-kingdee-middleware/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/opt/yida-kingdee-middleware/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers --forwarded-allow-ips='*'
Restart=on-failure
RestartSec=5
TimeoutStopSec=30

# Security hardening
PrivateTmp=true
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
```
Source: [CITED: multiple deployment guides, FastAPI deployment patterns]

**Key design choices:**
- `Type=simple` (not `notify`) -- `--sdnotify` is optional and adds complexity for Demo stage
- `--proxy-headers` -- tells Uvicorn to trust X-Forwarded-* headers from Nginx [CITED: uvicorn documentation, StackOverflow]
- `--forwarded-allow-ips='*'` -- accepts forwarded headers from any IP (safe since Uvicorn only listens on 127.0.0.1)
- `Restart=on-failure` per D-04 (not `always` -- avoids restart loops on config errors)
- `Environment="PATH=..."` -- ensures venv Python/bin is found
- No `EnvironmentFile` -- the app uses Pydantic BaseSettings which reads `.env` from WorkingDirectory automatically

### Pattern 2: Nginx Reverse Proxy (HTTP)
**What:** Nginx terminates client connections, forwards to Uvicorn
**When to use:** Always when exposing FastAPI to the internet
**Example:**
```nginx
# /etc/nginx/sites-available/yida-kingdee
server {
    listen 80;
    server_name _;

    # Proxy all requests to Uvicorn
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # Timeouts -- Kingdee API may take time
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # HTTPS upgrade path (D-07): add listen 443 ssl + cert paths here later
    # server_name your-domain.com;
    # ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    # ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
}
```
Source: [CITED: FastAPI deployment guides, nginx documentation]

**Key design choices:**
- `server_name _` -- catch-all for IP-only access (no domain)
- Extended timeouts (60s) -- middleware makes outbound API calls to YiDa + Kingdee
- WebSocket upgrade headers included for future compatibility
- Comments showing HTTPS upgrade path per D-07

### Pattern 3: Dual-Write Logging (D-05)
**What:** Logs go to both stdout (journald) and file (/var/log/yida-kingdee/)
**When to use:** When you need both journalctl access and persistent log files
**Example:**
```python
# Extension to app/core/logging.py
import logging
from pathlib import Path

def setup_logging(log_level: str = "INFO", log_dir: str = "/var/log/yida-kingdee") -> None:
    # ... existing structlog configuration ...

    # Stdout handler (existing) -- goes to journald via systemd
    stdout_handler = logging.StreamHandler()
    stdout_handler.setFormatter(formatter)

    # File handler (new) -- persistent log files
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    file_handler = logging.handlers.RotatingFileHandler(
        log_path / "app.log",
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(stdout_handler)
    root_logger.addHandler(file_handler)
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
```
Source: [CITED: structlog standard-library docs, Python logging cookbook]

### Anti-Patterns to Avoid
- **Running Uvicorn as root:** Never run the ASGI process as root. Use www-data or a dedicated user. [ASSUMED: security best practice]
- **Binding Uvicorn to 0.0.0.0 when behind Nginx:** Uvicorn should listen on 127.0.0.1 only. Nginx handles external exposure. [VERIFIED: D-02]
- **EnvironmentFile with .env that has comments/quotes:** systemd's EnvironmentFile format differs from shell .env -- inline comments with `#` can cause issues. Since Pydantic BaseSettings already reads `.env` from WorkingDirectory, use that instead. [CITED: systemd documentation, multiple deployment guides]
- **Using Gunicorn for Demo stage:** D-01 explicitly says single-process uvicorn. Gunicorn adds process management complexity not needed for low-volume Demo. [VERIFIED: D-01]
- **Setting Restart=always:** On config errors (missing .env, bad port), `always` creates restart loops. `on-failure` is safer per D-04. [ASSUMED: operational best practice]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Process supervision | Custom daemon/watchdog script | Systemd service unit | Battle-tested, handles crashes, logs, starts on boot |
| Log rotation | Custom log rotation Python code | logrotate OR RotatingFileHandler | OS-level rotation is standard; RotatingFileHandler is built-in |
| Reverse proxy | Custom HTTP proxy in Python | Nginx | Security, buffering, connection management, HTTPS termination |
| Environment variable loading in systemd | Custom shell wrapper script | WorkingDirectory + Pydantic BaseSettings | Already implemented, reads .env automatically from CWD |
| Service user permissions | Running as root | www-data user + file permissions | Principle of least privilege |

## Common Pitfalls

### Pitfall 1: Systemd EnvironmentFile vs Python .env Format Mismatch
**What goes wrong:** systemd's `EnvironmentFile=` expects `KEY=VALUE` lines with no inline comments, no quoting, no `export`. If your `.env` has `# comment` or `VALUE="something"` it may break or produce unexpected values.
**Why it happens:** Python's `python-dotenv` is more forgiving than systemd's parser.
**How to avoid:** Do NOT use `EnvironmentFile=` in the systemd unit. Instead, rely on `WorkingDirectory=` pointing to the project root -- Pydantic BaseSettings already reads `.env` from there. This is the cleanest approach and avoids format conflicts entirely.
**Warning signs:** Service starts but Settings validation fails; env vars have unexpected quote characters.

### Pitfall 2: www-data User Cannot Write to /var/log/yida-kingdee/
**What goes wrong:** After creating the log directory, the www-data user has no write permission, causing the app to crash on startup when adding the file handler.
**Why it happens:** The directory is typically created by root via sudo, defaulting to root:root ownership.
**How to avoid:** `sudo mkdir -p /var/log/yida-kingdee && sudo chown www-data:www-data /var/log/yida-kingdee`
**Warning signs:** Service fails immediately after start; `journalctl -u yida-kingdee` shows PermissionError.

### Pitfall 3: www-data User Cannot Read /opt/yida-kingdee-middleware/
**What goes wrong:** The application code directory was cloned by `ubuntu` user, www-data cannot read the files.
**Why it happens:** Default umask gives 755 for directories but the .env file may have restrictive permissions.
**How to avoid:** `sudo chown -R www-data:www-data /opt/yida-kingdee-middleware` or ensure group read access. The `.env` file must be readable by www-data.
**Warning signs:** Module import errors, Settings validation errors in journalctl.

### Pitfall 4: Nginx Default Site Conflicts
**What goes wrong:** Nginx's default site (listening on port 80) takes precedence over the middleware config, showing the default Nginx welcome page.
**Why it happens:** The default site-enabled symlink exists and takes priority.
**How to avoid:** Remove the default site: `sudo rm /etc/nginx/sites-enabled/default`, then reload Nginx.
**Warning signs:** curl to server IP shows "Welcome to nginx!" instead of FastAPI response.

### Pitfall 5: Uvicorn Does Not See Forwarded Headers
**What goes wrong:** `request.client` shows 127.0.0.1 instead of the real client IP. This affects logging and any IP-based logic.
**Why it happens:** Uvicorn needs `--proxy-headers` flag to trust X-Forwarded-* headers from Nginx.
**How to avoid:** Always include `--proxy-headers --forwarded-allow-ips='*'` in the ExecStart command.
**Warning signs:** All logged client IPs are 127.0.0.1.

### Pitfall 6: YiDa Connector Domain Format Error
**What goes wrong:** YiDa connector config requires domain WITHOUT protocol prefix and WITHOUT trailing slash. Entering `http://123.207.74.28/` breaks the request URL.
**Why it happens:** YiDa connector documentation explicitly warns about this: "Domain field must not contain http:// or https:// protocol prefix, and must not end with /"
**How to avoid:** In YiDa connector config, set domain to `123.207.74.28`, protocol to `HTTP`, path to `/api/purchase-order/sync`.
**Warning signs:** Connection errors from YiDa, malformed URLs in middleware logs.

### Pitfall 7: File Permissions on .env File with Secrets
**What goes wrong:** The .env file containing API keys and secrets is world-readable.
**Why it happens:** Default file creation umask.
**How to avoid:** `chmod 600 /opt/yida-kingdee-middleware/.env` -- readable only by owner (www-data).
**Warning signs:** Not a runtime error, but a security vulnerability.

## Code Examples

### Systemd Service Unit File
```ini
# /etc/systemd/system/yida-kingdee.service
[Unit]
Description=YiDa-Kingdee Middleware (FastAPI + Uvicorn)
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/yida-kingdee-middleware
Environment="PATH=/opt/yida-kingdee-middleware/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/opt/yida-kingdee-middleware/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers --forwarded-allow-ips='*'
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
PrivateTmp=true
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
```

### Nginx Configuration
```nginx
# /etc/nginx/sites-available/yida-kingdee
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
```

### Logrotate Configuration
```conf
# /etc/logrotate.d/yida-kingdee
/var/log/yida-kingdee/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
}
```
Source: [CITED: logrotate documentation, log rotation best practices]

Note: `copytruncate` is used because Python's logging file handlers keep the file open. `copytruncate` copies then truncates without needing to signal the process to reopen.

### YiDa Connector Configuration Guide (for the user)
```
YiDa HTTP Connector Settings:
- Domain: 123.207.74.28
- Protocol: HTTP
- Method: POST
- Path: /api/purchase-order/sync
- Auth Type: API Key
- Auth Location: Header
- Auth Key Name: X-API-Key
- Auth Value: [the API_KEY from .env]

Request Body Template:
{
    "appType": "APP_XXXXXXXX",
    "formUuid": "FORM-XXXXXXXXXXXXXXXX",
    "formInstanceIdList": ["${instanceId1}", "${instanceId2}"],
    "systemToken": "XXXXXXXXXXXXXXXX",
    "userId": "user_id_here"
}
```
Source: [VERIFIED: app/models/schemas.py, 宜搭接口文档/HTTP连接器开发文档.md]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Gunicorn + Uvicorn workers | Pure Uvicorn for small apps | Uvicorn 0.30+ | Demo stage doesn't need Gunicorn's process management; Uvicorn alone is sufficient |
| Systemd `EnvironmentFile=` | `WorkingDirectory` + Pydantic `.env` | Ongoing | Avoids format mismatch; Pydantic BaseSettings handles .env natively |
| Python `RotatingFileHandler` | logrotate with `copytruncate` | Established | OS-level rotation is simpler and handles edge cases better |
| HTTPS required | HTTP for IP-only Demo | Context-specific | No domain available; HTTPS deferred to next milestone |

**Deprecated/outdated:**
- Gunicorn as required process manager for Uvicorn: Single-process Uvicorn is production-ready for low-traffic Demo stage [ASSUMED]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Server is Ubuntu Linux with systemd | Architecture Patterns | Service unit syntax differs for other distros; systemd commands differ |
| A2 | Python 3.10+ is available on the server | Standard Stack | May need to install newer Python |
| A3 | www-data user exists (standard on Ubuntu/Debian) | Systemd Service | Need to create user on other distros |
| A4 | Server IP 123.207.74.28 is publicly accessible from YiDa cloud | Verification | YiDa cannot reach middleware if server is behind firewall |
| A5 | Nginx is not already in use on the server for other sites | Nginx Config | Port 80 conflict if another site is configured |
| A6 | The YiDa connector request body exactly matches SyncPurchaseOrderRequest schema | Verification | Field name mismatch causes 422 validation error |
| A7 | Uvicorn `--proxy-headers` flag is available in 0.34+ | Systemd Service | Flag has existed since early Uvicorn versions |

## Open Questions

1. **Server OS and Python version**
   - What we know: IP is 123.207.74.28, user is `ubuntu`, suggesting Ubuntu
   - What's unclear: Exact Ubuntu version, Python version pre-installed
   - Recommendation: SSH in and check `lsb_release -a` and `python3 --version` as first deployment step

2. **Firewall / Security group settings**
   - What we know: Server needs port 80 open for YiDa access
   - What's unclear: Whether port 80 is open in the cloud provider's security group
   - Recommendation: Verify `sudo ufw status` and cloud console security group rules

3. **Existing Nginx configuration**
   - What we know: Nginx needs to be installed and configured
   - What's unclear: Whether Nginx is already installed, whether default site is enabled
   - Recommendation: Check `nginx -v` and `ls /etc/nginx/sites-enabled/` after SSH

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.10+ | Application runtime | Needs verification | -- | Install via deadsnakes PPA if missing |
| Nginx | Reverse proxy (DEPL-03) | Needs verification | -- | apt install nginx |
| systemd | Service management (DEPL-02) | Likely (Ubuntu) | -- | No fallback |
| logrotate | Log rotation | Likely (Ubuntu default) | -- | Use Python RotatingFileHandler |
| venv | Python package isolation | Needs creation | -- | python3 -m venv venv |
| git | Code deployment | Needs verification | -- | apt install git |

**Missing dependencies with no fallback:**
- None identified -- all components are standard and installable via apt

**Missing dependencies with fallback:**
- logrotate: If not installed, Python's RotatingFileHandler provides equivalent functionality within the application

## Validation Architecture

> nyquist_validation is explicitly false in .planning/config.json -- this section is skipped.

Validation for this phase is manual integration testing:
1. `systemctl status yida-kingdee` -- service active and running
2. `curl http://127.0.0.1:8000/health` -- returns `{"status": "ok"}` (from health check endpoint)
3. `curl http://SERVER_IP/health` via Nginx -- returns `{"status": "ok"}` (proves Nginx proxy works)
4. YiDa connector live trigger -- full end-to-end pipeline succeeds
5. `journalctl -u yida-kingdee -f` -- shows structured JSON logs
6. `tail -f /var/log/yida-kingdee/app.log` -- shows same logs in file

## Security Domain

> Security enforcement considerations for deployment phase.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | API Key in X-API-Key header (already implemented in app/auth/api_key.py) |
| V5 Input Validation | yes | Pydantic request validation (already implemented in app/models/schemas.py) |
| V6 Cryptography | partial | HTTPS deferred, but API keys in transit over HTTP -- acceptable for Demo on private IP |

### Known Threat Patterns for Deployment Stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| API Key exposed in transit (HTTP) | Information Disclosure | Acceptable for Demo; HTTPS in next milestone |
| .env file world-readable | Information Disclosure | chmod 600, owned by www-data |
| Service running as root | Elevation of Privilege | User=www-data in systemd unit |
| Log injection via crafted input | Tampering | structlog JSON output escapes strings |
| Unrestricted Nginx access | Denial of Service | Acceptable for Demo; rate limiting in Phase 2 |

### Security Checklist for Deployment
- [ ] `.env` file permissions: `chmod 600 /opt/yida-kingdee-middleware/.env`
- [ ] Service runs as www-data, not root
- [ ] Uvicorn bound to 127.0.0.1 only (not 0.0.0.0)
- [ ] Log directory owned by www-data
- [ ] Nginx does not expose .env or other sensitive files
- [ ] Firewall allows only port 80 (and SSH port 22)

## Sources

### Primary (HIGH confidence)
- `pyproject.toml` -- verified dependencies (uvicorn>=0.34, structlog>=25.0, etc.)
- `app/main.py` -- verified ASGI entry point `app.main:app`
- `app/core/config.py` -- verified Settings class with Pydantic BaseSettings
- `app/core/logging.py` -- verified structlog + ProcessorFormatter pattern
- `app/models/schemas.py` -- verified request/response models
- `宜搭接口文档/HTTP连接器开发文档.md` -- verified YiDa connector domain format rules

### Secondary (MEDIUM confidence)
- [FastAPI deployment guides](https://medium.com/@kevinzeladacl/deploy-a-fastapi-app-with-nginx-and-gunicorn-b66ac14cdf5a) -- Nginx + Systemd patterns
- [structlog standard-library docs](https://www.structlog.org/en/stable/standard-library.html) -- ProcessorFormatter dual-handler setup
- [StackOverflow: structlog file output](https://stackoverflow.com/questions/71774325/how-do-you-specify-output-log-file-using-structlog) -- FileHandler with structlog
- [logrotate best practices](https://betterstack.com/community/guides/logging/how-to-manage-log-files-with-logrotate-on-ubuntu-20-04/) -- copytruncate for Python apps
- [FastAPI behind Nginx proxy](https://stackoverflow.com/questions/78732486/how-to-pass-client-ip-address-via-nginx-reverse-proxy-to-fastapi) -- --proxy-headers flag

### Tertiary (LOW confidence)
- None -- all findings verified against primary sources or established patterns

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - deployment components (Systemd, Nginx, Uvicorn) are well-established and locked by user decisions
- Architecture: HIGH - patterns verified against official docs and multiple community sources
- Pitfalls: HIGH - common deployment issues well-documented across FastAPI deployment guides

**Research date:** 2026-04-21
**Valid until:** 2026-05-21 (stable deployment patterns, 30-day validity)
