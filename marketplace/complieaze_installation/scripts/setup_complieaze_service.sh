# #!/usr/bin/env bash
# # Must be run as root
# set -euo pipefail

# SERVICE_NAME="ellm"
# USER="azureuser"
# HOME_DIR="/home/${USER}"
# WRAPPER="${HOME_DIR}/scripts/start_ellm.sh"
# SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

# # 1) Write the wrapper script with absolute paths
# cat > "${WRAPPER}" <<'EOF'
# #!/usr/bin/env bash
# set -euo pipefail

# # Activate the virtual environment (absolute path!)
# source "/home/azureuser/.venv/bin/activate"

# # Ensure uv is available
# export PATH="/home/azureuser/.local/bin:${PATH}"

# # Install or upgrade your wheel
# uv pip install --break-system-packages --upgrade "/home/azureuser/scripts/dist/"*.whl

# # Run the app
# exec ellm
# EOF

# # Ensure wrapper owned & executable
# chown "${USER}:${USER}" "${WRAPPER}"
# chmod 755              "${WRAPPER}"

# # 2) Write the systemd unit file
# cat > "${SERVICE_FILE}" <<EOF
# [Unit]
# Description=Complieaze (ellm) Web Application
# After=network.target

# [Service]
# Type=simple
# User=${USER}
# WorkingDirectory=${HOME_DIR}
# # set HOME so ${HOME} expansion works
# Environment=HOME=${HOME_DIR}
# Environment=PATH=${HOME_DIR}/.venv/bin:${HOME_DIR}/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
# ExecStart=${WRAPPER}
# Restart=always
# StandardOutput=journal
# StandardError=journal

# [Install]
# WantedBy=multi-user.target
# EOF

# # 3) Fix ownership on .venv and dist so azureuser can write temp files
# echo "Fixing venv & dist permissions…"
# chown -R "${USER}:${USER}" "${HOME_DIR}/.venv"
# chown -R "${USER}:${USER}" "${HOME_DIR}/scripts/dist"
# echo "Permissions corrected."

# # 4) Reload, enable, restart
# systemctl daemon-reload
# systemctl enable "${SERVICE_NAME}.service"
# systemctl restart "${SERVICE_NAME}.service"

# echo "✅ Service ${SERVICE_NAME} restarted. Check status with: sudo systemctl status ${SERVICE_NAME}.service"























#!/usr/bin/env bash
# Must be run as root
set -euo pipefail

SERVICE_NAME="ellm"
USER="azureuser"
HOME_DIR="/home/${USER}"
WRAPPER="${HOME_DIR}/scripts/start_ellm.sh"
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
exec ellm
EOF

# 2) Make the wrapper executable and set ownership
chown "${USER}:${USER}" "${WRAPPER}"
chmod 755 "${WRAPPER}"

# 3) Write the systemd service unit file
cat > "${SERVICE_FILE}" <<EOF
[Unit]
Description=Complieaze (ellm) Web Application
After=network.target

[Service]
Type=simple
User=${USER}
WorkingDirectory=${HOME_DIR}
# ✅ Set HOME and PATH for correct non-login shell behavior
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
chown -R "${USER}:${USER}" "${HOME_DIR}/.venv"
chown -R "${USER}:${USER}" "${HOME_DIR}/scripts/dist"
echo "✅ Permissions corrected."

# 5) Reload systemd, enable & restart service
systemctl daemon-reload
systemctl enable "${SERVICE_NAME}.service"
systemctl restart "${SERVICE_NAME}.service"

echo "✅ Service ${SERVICE_NAME} restarted. Check with: sudo systemctl status ${SERVICE_NAME}.service"
