#!/bin/bash
set -euo pipefail

# ============================================================
# YiDa-Kingdee Middleware - Server Setup Script
# ============================================================
# Idempotent: safe to re-run. Does NOT start the service
# (user must configure .env first).
# ============================================================

echo "=== YiDa-Kingdee Middleware Server Setup ==="
echo ""

# 1. Install system packages
echo "[1/11] Installing system packages..."
sudo apt update -qq
sudo apt install -y python3 python3-venv python3-pip nginx logrotate git

# 2. Create application directory
echo "[2/11] Creating application directory..."
sudo mkdir -p /opt/yida-kingdee-middleware

# 3. Create log directory with correct ownership
echo "[3/11] Creating log directory..."
sudo mkdir -p /var/log/yida-kingdee
sudo chown www-data:www-data /var/log/yida-kingdee

# 4. Copy logrotate configuration
echo "[4/11] Installing logrotate configuration..."
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
sudo cp "${SCRIPT_DIR}/logrotate.conf" /etc/logrotate.d/yida-kingdee

# 5. Copy systemd service unit
echo "[5/11] Installing systemd service unit..."
sudo cp "${SCRIPT_DIR}/yida-kingdee.service" /etc/systemd/system/yida-kingdee.service

# 6. Reload systemd daemon
echo "[6/11] Reloading systemd daemon..."
sudo systemctl daemon-reload

# 7. Enable service (but do NOT start it)
echo "[7/11] Enabling service (will not start yet)..."
sudo systemctl enable yida-kingdee

# --- Nginx configuration -- per D-06, D-07, D-08 ---

# 8. Remove Nginx default site
echo "[8/11] Removing Nginx default site..."
sudo rm -f /etc/nginx/sites-enabled/default

# 9. Copy Nginx site configuration
echo "[9/11] Installing Nginx site configuration..."
sudo cp "${SCRIPT_DIR}/nginx.conf" /etc/nginx/sites-available/yida-kingdee

# 10. Create symlink and test config
echo "[10/11] Enabling Nginx site..."
sudo ln -sf /etc/nginx/sites-available/yida-kingdee /etc/nginx/sites-enabled/yida-kingdee
sudo nginx -t

# 11. Reload Nginx
echo "[11/11] Reloading Nginx..."
sudo systemctl reload nginx

echo "Setup complete!"
echo ""
echo "=== Next Steps ==="
echo ""
echo "1. Clone the application code:"
echo "   cd /opt/yida-kingdee-middleware"
echo "   sudo git clone <your-repo-url> ."
echo ""
echo "2. Create .env from .env.example and fill in real values:"
echo "   sudo cp .env.example .env"
echo "   sudo nano .env"
echo ""
echo "3. Set secure permissions on .env:"
echo "   sudo chown www-data:www-data /opt/yida-kingdee-middleware/.env"
echo "   sudo chmod 600 /opt/yida-kingdee-middleware/.env"
echo ""
echo "4. Create virtual environment and install dependencies:"
echo "   sudo python3 -m venv /opt/yida-kingdee-middleware/venv"
echo "   sudo /opt/yida-kingdee-middleware/venv/bin/pip install -e /opt/yida-kingdee-middleware"
echo ""
echo "5. Ensure www-data owns the application directory:"
echo "   sudo chown -R www-data:www-data /opt/yida-kingdee-middleware"
echo ""
echo "6. Start the service:"
echo "   sudo systemctl start yida-kingdee"
echo ""
echo "7. Verify it is running:"
echo "   sudo systemctl status yida-kingdee"
echo "   curl http://127.0.0.1:8000/health"
echo "   curl http://123.207.74.28/health"
echo ""
