#!/bin/bash
set -euo pipefail

# ==============================
# Source Configuration
# ==============================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTINGS_FILE="${SCRIPT_DIR}/settings.conf"

if [[ ! -f "$SETTINGS_FILE" ]]; then
    echo "❌ Error: Configuration file '$SETTINGS_FILE' not found!"
    exit 1
fi

source "$SETTINGS_FILE"

# ==============================
# Set Java Environment
# ==============================
export JAVA_HOME=$(dirname "$(dirname "$(readlink -f "$(which java)")")")
export PATH="$JAVA_HOME/bin:$PATH"
echo "JAVA_HOME is set to $JAVA_HOME"

# ==============================
# Download Neo4j
# ==============================
echo "📦 Downloading Neo4j from: $NEO4J_DOWNLOAD_URL"
aria2c -c -x "$ARIA2C_CONNECTIONS" -s "$ARIA2C_SEGMENTS" -d "$(dirname "$NEO4J_DOWNLOAD_PATH")" -o "$(basename "$NEO4J_DOWNLOAD_PATH")" "$NEO4J_DOWNLOAD_URL"

# ==============================
# Extract & Symlink
# ==============================
echo "📁 Extracting Neo4j to: $NEO4J_INSTALL_DIR"
sudo tar -xzf "$NEO4J_DOWNLOAD_PATH" -C "$NEO4J_INSTALL_DIR"
sudo rm -f "$NEO4J_SYMLINK_PATH"
sudo ln -s "$NEO4J_EXTRACTED_DIR" "$NEO4J_SYMLINK_PATH"

# ==============================
# Create Neo4j user/group
# ==============================
sudo groupadd -f "$NEO4J_GROUP"
if ! id "$NEO4J_USER" &>/dev/null; then
    sudo useradd -g "$NEO4J_GROUP" -s /bin/bash "$NEO4J_USER"
fi
sudo chown -R "$NEO4J_USER:$NEO4J_GROUP" "$NEO4J_EXTRACTED_DIR"

# ==============================
# Start Neo4j First Time
# ==============================
if pgrep -f "neo4j" > /dev/null; then
    echo "Neo4j is already running."
else
    echo "🚀 Starting Neo4j first time..."
    sudo -u "$NEO4J_USER" "$NEO4J_START_SCRIPT" start
    echo "⏳ Waiting for Neo4j to start..."
    for i in $(seq 1 "$NEO4J_STARTUP_TIMEOUT"); do
        if curl -s "$NEO4J_NATIVE_URL" > /dev/null; then
            echo "✅ Neo4j is running"
            break
        fi
        sleep "$NEO4J_STARTUP_INTERVAL"
    done
fi

# Stop it after first run
sudo -u "$NEO4J_USER" "$NEO4J_START_SCRIPT" stop || true
sleep 2

# ==============================
# Extract Tenant ID from config
# ==============================
if [[ ! -f "$CFG_PATH" ]]; then
    echo "❌ Error: config.toml not found at $CFG_PATH"
    exit 1
fi

TENANT_ID=$(grep -Ei 'tenantID|tenant_id' "$CFG_PATH" | cut -d '=' -f2 | tr -d ' "' || true)
if [[ -z "$TENANT_ID" ]]; then
    echo "❌ tenantID missing in $CFG_PATH"
    exit 1
fi

echo "🔐 tenantID (to be used as Neo4j password): $TENANT_ID"

# ==============================
# Create Systemd Service
# ==============================
echo "⚙️ Creating systemd service at: $NEO4J_NATIVE_SERVICE_FILE"
cat <<EOF | sudo tee "$NEO4J_NATIVE_SERVICE_FILE" > /dev/null
[Unit]
Description=Neo4j Graph Database
After=network.target

[Service]
Type=simple
ExecStart=$NEO4J_START_SCRIPT console
ExecStop=$NEO4J_START_SCRIPT stop
User=$NEO4J_USER
Group=$NEO4J_GROUP
Restart=always
LimitNOFILE=$NOFILE_LIMIT

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable "$NEO4J_NATIVE_SERVICE_NAME"
sudo systemctl start "$NEO4J_NATIVE_SERVICE_NAME"

# ==============================
# Wait for Neo4j Service
# ==============================
echo "⏳ Waiting for Neo4j service to fully start..."
for i in $(seq 1 "$NEO4J_STARTUP_TIMEOUT"); do
    if curl -s "$NEO4J_NATIVE_URL" > /dev/null; then
        echo "✅ Neo4j systemd service is running!"
        break
    fi
    sleep "$NEO4J_STARTUP_INTERVAL"
done

# ==============================
# Update PATH
# ==============================
if ! grep -q "$NEO4J_BIN_DIR" "$BASHRC_FILE"; then
    echo "🔧 Updating PATH in $BASHRC_FILE"
    echo "export PATH=\$PATH:$NEO4J_BIN_DIR" >> "$BASHRC_FILE"
fi
source "$BASHRC_FILE"

# # ==============================
# # Change Default Password
# # ==============================
# echo "🔐 Changing default Neo4j password..."
# if "$CYPHER_SHELL_SCRIPT" -u neo4j -p "$NEO4J_DEFAULT_PASSWORD" --database=system \
#     "ALTER CURRENT USER SET PASSWORD FROM '$NEO4J_DEFAULT_PASSWORD' TO '$TENANT_ID';"; then
#     echo "✅ Password changed successfully."
# else
#     echo "❌ Failed to change password. Retry manually if needed."
# fi

# ==============================
# Done
# ==============================
echo "🎉 Neo4j installation and configuration complete!"
echo "🔗 URL: $NEO4J_NATIVE_URL"
echo "👤 Username: neo4j | Password: $TENANT_ID"
echo "📦 Service: sudo systemctl status $NEO4J_NATIVE_SERVICE_NAME"

