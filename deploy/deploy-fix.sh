#!/bin/bash
# ============================================================
# YiDa-Kingdee Middleware - One-Click Deploy Script
# ============================================================
# Usage:
#   1. Upload project to server: scp -r ./ ubuntu@SERVER:~/yida-middleware/
#   2. Run: bash deploy/deploy-fix.sh
#   3. If .env is new, edit it, then re-run this script
# ============================================================

set -euo pipefail

APP_DIR="/opt/yida-kingdee-middleware"
CURRENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo ""
echo "============================================"
echo "  YiDa-Kingdee Middleware Deploy"
echo "============================================"
echo "  Source: ${CURRENT_DIR}"
echo "  Target: ${APP_DIR}"
echo ""

# ----------------------------------------------------------
# Step 1: Fix CRLF line endings (Windows -> Linux)
# ----------------------------------------------------------
echo "[1/10] Fixing CRLF line endings..."
find "${CURRENT_DIR}" -type f \( -name "*.py" -o -name "*.sh" -o -name "*.ini" \
    -o -name "*.cfg" -o -name "*.txt" -o -name "*.md" \
    -o -name "*.conf" -o -name "*.service" -o -name "*.mako" \) \
    -exec sed -i 's/\r$//' {} +
echo "  Done."

# ----------------------------------------------------------
# Step 2: Copy files to /opt
# ----------------------------------------------------------
echo "[2/10] Copying application files..."
sudo mkdir -p "${APP_DIR}"
sudo rsync -a --exclude='.git' \
    --exclude='node_modules' \
    --exclude='__pycache__' \
    --exclude='.claude' \
    --exclude='.gsd' \
    --exclude='.mcp.json' \
    --exclude='.planning' \
    --exclude='.bg-shell' \
    --exclude='venv' \
    --exclude='data' \
    "${CURRENT_DIR}/" "${APP_DIR}/"
echo "  Done."

# ----------------------------------------------------------
# Step 3: Install system packages
# ----------------------------------------------------------
echo "[3/10] Installing system packages..."
sudo apt update -qq
sudo apt install -y python3 python3-venv python3-pip nginx logrotate git curl
echo "  Done."

# ----------------------------------------------------------
# Step 4: Install Node.js 20 (for frontend build)
# ----------------------------------------------------------
echo "[4/10] Installing Node.js..."
if command -v node &>/dev/null && [ "$(node -v | cut -d. -f1 | tr -d 'v')" -ge 18 ]; then
    echo "  Node.js $(node -v) already installed, skipping."
else
    curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
    sudo apt install -y nodejs
    echo "  Installed Node.js $(node -v)."
fi

# ----------------------------------------------------------
# Step 5: Python venv + deps (pin bcrypt<4.1 for passlib compat)
# ----------------------------------------------------------
echo "[5/10] Setting up Python environment..."
if [ ! -d "${APP_DIR}/venv" ]; then
    sudo python3 -m venv "${APP_DIR}/venv"
fi
sudo "${APP_DIR}/venv/bin/pip" install --upgrade pip -q
sudo "${APP_DIR}/venv/bin/pip" install -e "${APP_DIR}" -q
sudo "${APP_DIR}/venv/bin/pip" install "bcrypt>=4.0,<4.1" -q
echo "  Done."

# ----------------------------------------------------------
# Step 6: Build frontend
# ----------------------------------------------------------
echo "[6/10] Building frontend..."
cd "${APP_DIR}/app/frontend"
sudo npm install --legacy-peer-deps 2>/dev/null
sudo npm run build
echo "  Done."

# ----------------------------------------------------------
# Step 7: Configure .env
# ----------------------------------------------------------
cd "${APP_DIR}"
echo "[7/10] Configuring environment..."
if [ ! -f "${APP_DIR}/.env" ]; then
    if [ -f "${APP_DIR}/.env.example" ]; then
        sudo cp "${APP_DIR}/.env.example" "${APP_DIR}/.env"
    fi
    echo ""
    echo "  ================================================"
    echo "    .env file created with DEFAULT values!"
    echo "    You MUST edit it before starting the service."
    echo "  ================================================"
    echo ""
    echo "  Run:  sudo nano ${APP_DIR}/.env"
    echo ""
    echo "  Required fields:"
    echo "    API_KEY / KINGDEE_HOST / KINGDEE_APP_SECRET"
    echo "    KINGDEE_IDENTITY / KINGDEE_USERNAME"
    echo "    KINGDEE_ACCOUNT_ID / DINGTALK_APP_KEY"
    echo "    DINGTALK_APP_SECRET / JWT_SECRET"
    echo ""
    echo "  After editing .env, re-run this script."
    echo ""
    sudo chown www-data:www-data "${APP_DIR}/.env"
    sudo chmod 600 "${APP_DIR}/.env"
    exit 0
fi

if grep -q "your_api_key_here" "${APP_DIR}/.env" 2>/dev/null; then
    echo ""
    echo "  WARNING: .env still has default placeholder values!"
    echo "  Edit it now:  sudo nano ${APP_DIR}/.env"
    echo "  Then re-run this script."
    echo ""
    exit 1
fi

sudo chown www-data:www-data "${APP_DIR}/.env"
sudo chmod 600 "${APP_DIR}/.env"
echo "  .env configured."

# ----------------------------------------------------------
# Step 8: Initialize / migrate database
# ----------------------------------------------------------
echo "[8/10] Initializing database..."
sudo mkdir -p "${APP_DIR}/data"
sudo chown -R www-data:www-data "${APP_DIR}/data"
sudo find "${APP_DIR}/alembic" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
cd "${APP_DIR}"

DB_PATH="${APP_DIR}/data/middleware.db"
if [ -f "${DB_PATH}" ]; then
  echo "  Database exists, patching schema..."
  sudo -u www-data "${APP_DIR}/venv/bin/python" -c "
import sqlite3, json
conn = sqlite3.connect('${DB_PATH}')

# Patch scheme_steps.data_payload_format
step_cols = {r[1] for r in conn.execute('PRAGMA table_info(scheme_steps)').fetchall()}
if 'data_payload_format' not in step_cols:
    conn.execute(\"ALTER TABLE scheme_steps ADD COLUMN data_payload_format VARCHAR(20) DEFAULT 'array'\")
    conn.commit()
    print('  Added column: scheme_steps.data_payload_format')

# Patch schemes.subtable_field_groups
scheme_cols = {r[1] for r in conn.execute('PRAGMA table_info(schemes)').fetchall()}
if 'subtable_field_groups' not in scheme_cols:
    conn.execute(\"ALTER TABLE schemes ADD COLUMN subtable_field_groups JSON DEFAULT '{}'\")
    conn.commit()
    print('  Added column: schemes.subtable_field_groups')

# Seed supplier scheme sub-table layout (idempotent: only updates if empty)
SUPPLIER_ID = 'a41a596d-31c9-4718-9eab-8378b7b724d5'
SUBTABLE_GROUPS = {
    'entry_bank':          ['bankaccount', 'accountname', 'bank_number'],
    'entry_linkman':       ['linkman', 'bizpartner_phone'],
    'entry_groupstandard': ['standardid_number', 'standardid_name'],
}
row = conn.execute(
    \"SELECT subtable_field_groups FROM schemes WHERE id = ?\", (SUPPLIER_ID,)
).fetchone()
if row is not None:
    current = row[0]
    if isinstance(current, str):
        try:
            current = json.loads(current)
        except (ValueError, TypeError):
            current = {}
    if not current:
        conn.execute(
            \"UPDATE schemes SET subtable_field_groups = ? WHERE id = ?\",
            (json.dumps(SUBTABLE_GROUPS, ensure_ascii=False), SUPPLIER_ID),
        )
        conn.commit()
        print('  Seeded subtable_field_groups for supplier scheme')
    else:
        print('  Supplier scheme subtable_field_groups already configured, skipping')
else:
    print('  Supplier scheme not found, skipping seed (run once after scheme exists)')

conn.close()
"
  # Stamp alembic to latest revision to skip broken migration chain
  sudo -u www-data "${APP_DIR}/venv/bin/python" -m alembic stamp head 2>/dev/null || true
else
  echo "  New database, running migrations..."
  # Patch migration chain for fresh DB, then upgrade
  WRITEBACK_MIG="${APP_DIR}/alembic/versions/d8a9c0e1f234_add_writeback_tables.py"
  if [ -f "${WRITEBACK_MIG}" ]; then
      sed -i "s/'fcb7a7386877'/'b2c3d4e5f6a7'/" "${WRITEBACK_MIG}"
  fi
  sudo -u www-data "${APP_DIR}/venv/bin/python" -m alembic upgrade head
fi
echo "  Done."

# ----------------------------------------------------------
# Step 9: Install systemd + nginx + logrotate
# ----------------------------------------------------------
echo "[9/10] Installing system services..."

sudo cp "${APP_DIR}/deploy/logrotate.conf" /etc/logrotate.d/yida-kingdee
sudo mkdir -p /var/log/yida-kingdee
sudo chown www-data:www-data /var/log/yida-kingdee

sudo cp "${APP_DIR}/deploy/yida-kingdee.service" /etc/systemd/system/yida-kingdee.service
sudo systemctl daemon-reload
sudo systemctl enable yida-kingdee

sudo rm -f /etc/nginx/sites-enabled/default
sudo cp "${APP_DIR}/deploy/nginx.conf" /etc/nginx/sites-available/yida-kingdee
sudo ln -sf /etc/nginx/sites-available/yida-kingdee /etc/nginx/sites-enabled/yida-kingdee
sudo nginx -t
echo "  Done."

# ----------------------------------------------------------
# Step 10: Set ownership and start
# ----------------------------------------------------------
echo "[10/10] Starting service..."
sudo chown -R www-data:www-data "${APP_DIR}"
sudo systemctl restart yida-kingdee
sudo systemctl reload nginx
echo "  Done."

# ----------------------------------------------------------
# Verify
# ----------------------------------------------------------
echo ""
echo "============================================"
echo "  Deployment Complete!"
echo "============================================"
echo ""

sleep 2

if sudo systemctl is-active --quiet yida-kingdee; then
    echo "  Service:   RUNNING"
else
    echo "  Service:   FAILED"
    echo "  Logs:      sudo journalctl -u yida-kingdee --no-pager -n 20"
fi

HEALTH=$(curl -sf http://127.0.0.1:1660/health 2>/dev/null || echo "unreachable")
echo "  Health:    ${HEALTH}"
echo ""
echo "  Access:"
echo "    Admin UI: http://$(hostname -I | awk '{print $1}'):1660/admin/"
echo "    API Docs: http://$(hostname -I | awk '{print $1}'):1660/docs"
echo "    Health:   http://$(hostname -I | awk '{print $1}'):1660/health"
echo ""
echo "  Default login: admin / admin123"
echo ""
echo "  Tencent Cloud: make sure port 1660 is open in security group!"
echo ""
