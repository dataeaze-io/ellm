#!/usr/bin/env bash
# Must be run as root
set -euo pipefail

# --- Load configuration from settings.conf ---
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${SCRIPT_DIR}/settings.conf"

if [[ -f "$CONFIG_FILE" ]]; then
    source "$CONFIG_FILE"
    echo "✅ Loaded configuration from $CONFIG_FILE"
else
    echo "❌ settings.conf not found at $CONFIG_FILE"
    exit 1
fi

# --- Use variables from config or set defaults if missing ---
SERVICE_NAME="${WEBAPP_SERVICE_NAME:-complieaze_webapp}"
USER="${WEBAPP_USER:-azureuser}"
HOME_DIR="${AZURE_HOME:-/home/${USER}}"
WRAPPER="${WEBAPP_WRAPPER_SCRIPT:-${HOME_DIR}/scripts/start_ellm.sh}"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

# 1) Write the wrapper script with absolute paths
cat > "${WRAPPER}" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

# ✅ Set HOME explicitly for systemd non-login shell
export HOME="/home/azureuser"

# ✅ Activate the virtual environment
source "${HOME}/.venv/bin/activate"

# ✅ Ensure uv is in PATH
export PATH="${HOME}/.local/bin:${PATH}"

# ✅ Install or upgrade your wheel (scripts/dist path)
uv pip install --break-system-packages --upgrade "${HOME}/scripts/dist/"*.whl

# ✅ Run the app
exec complieaze_webapp
EOF

# 2) Make the wrapper executable and set ownership
chown "${USER}:${USER}" "${WRAPPER}"
chmod 755 "${WRAPPER}"

# 3) Write the systemd service unit file
cat > "${SERVICE_FILE}" <<EOF
[Unit]
Description=Complieaze (complieaze_webapp) Web Application
After=network.target

[Service]
Type=simple
User=${USER}
WorkingDirectory=${HOME_DIR}
Environment=HOME=${HOME_DIR}
Environment=PATH=${HOME_DIR}/.venv/bin:${HOME_DIR}/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
ExecStart=${WRAPPER}
Restart=always
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# 4) Fix ownership of critical directories
echo "🔧 Fixing venv & dist permissions..."
chown -R "${USER}:${USER}" "${VENV_PATH}"
chown -R "${USER}:${USER}" "${DIST_DIR}"
echo "✅ Permissions corrected."

# 5) Reload systemd, enable & restart service
systemctl daemon-reload
systemctl enable "${SERVICE_NAME}.service"
systemctl restart "${SERVICE_NAME}.service"

echo "✅ Service ${SERVICE_NAME} restarted. Check with: sudo systemctl status ${SERVICE_NAME}.service"
