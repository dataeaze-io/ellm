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

# --- Use centralized paths and vars ---
SERVICE_NAME="${WEBAPP_SERVICE_NAME}"
USER="${WEBAPP_USER}"
HOME_DIR="${AZURE_HOME}"
WRAPPER="${WEBAPP_WRAPPER_SCRIPT}"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

# 1) Write the wrapper script
echo "📝 Creating wrapper script at $WRAPPER..."
cat > "${WRAPPER}" <<EOF
#!/usr/bin/env bash
set -euo pipefail

export HOME="${HOME_DIR}"
source "${VENV_PATH}/bin/activate"
export PATH="${HOME_DIR}/.local/bin:\$PATH"

# Install or upgrade your wheel
uv pip install --break-system-packages --upgrade "${DIST_DIR}"/*.whl

# Run the webapp CLI entrypoint
exec complieaze_webapp
EOF

# 2) Make the wrapper executable and assign correct ownership
chmod 755 "${WRAPPER}"
chown "${USER}:${USER}" "${WRAPPER}"

# 3) Write the systemd service file
echo "📝 Creating systemd service file at $SERVICE_FILE..."
cat > "${SERVICE_FILE}" <<EOF
[Unit]
Description=Complieaze Web Application Service
After=network.target

[Service]
Type=simple
User=${USER}
WorkingDirectory=${HOME_DIR}
Environment=HOME=${HOME_DIR}
Environment=PATH=${VENV_PATH}/bin:${HOME_DIR}/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
ExecStart=${WRAPPER}
Restart=always
LimitAS=10240M
LimitRSS=10240M
MemoryMax=12G 
MemoryLimit=12G
StandardOutput=journal
StandardError=journal
SyslogIdentifier=complieaze-webapp

[Install]
WantedBy=multi-user.target
EOF

# 4) Fix ownership for required paths
echo "🔧 Fixing permissions..."
chown -R "${USER}:${USER}" "${VENV_PATH}" "${DIST_DIR}"

# 5) Reload systemd and start the service
echo "🔁 Reloading systemd and restarting service..."
systemctl daemon-reload
systemctl enable "${SERVICE_NAME}.service"
systemctl restart "${SERVICE_NAME}.service"

echo "✅ Service '${SERVICE_NAME}' setup complete. Use: sudo systemctl status ${SERVICE_NAME}.service"
