
#!/bin/bash
set -euo pipefail

# ==============================
# Global Configuration
# ==============================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTINGS_FILE="${SCRIPT_DIR}/settings.conf"

if [[ ! -f "$SETTINGS_FILE" ]]; then
    echo "❌ Error: Configuration file '$SETTINGS_FILE' not found!"
    exit 1
fi
source "$SETTINGS_FILE"

export JAVA_HOME=$(dirname "$(dirname "$(readlink -f "$(which java)")")")
export PATH="$JAVA_HOME/bin:$PATH"

# ==============================
# Functions
# ==============================

download_neo4j() {
    echo "📦 Downloading Neo4j from: $NEO4J_DOWNLOAD_URL"
    aria2c -c -x "$ARIA2C_CONNECTIONS" -s "$ARIA2C_SEGMENTS" \
        -d "$(dirname "$NEO4J_DOWNLOAD_PATH")" \
        -o "$(basename "$NEO4J_DOWNLOAD_PATH")" \
        "$NEO4J_DOWNLOAD_URL"
}

extract_and_symlink() {
    echo "📁 Extracting Neo4j to: $NEO4J_INSTALL_DIR"
    sudo tar -xzf "$NEO4J_DOWNLOAD_PATH" -C "$NEO4J_INSTALL_DIR"
    sudo rm -f "$NEO4J_SYMLINK_PATH"
    sudo ln -s "$NEO4J_EXTRACTED_DIR" "$NEO4J_SYMLINK_PATH"
}

create_user_and_permissions() {
    sudo groupadd -f "$NEO4J_GROUP"
    if ! id "$NEO4J_USER" &>/dev/null; then
        sudo useradd -g "$NEO4J_GROUP" -s /bin/bash "$NEO4J_USER"
    fi
    sudo chown -R "$NEO4J_USER:$NEO4J_GROUP" "$NEO4J_EXTRACTED_DIR"
}

start_neo4j_once() {
    if pgrep -f "neo4j" > /dev/null; then
        echo "Neo4j is already running."
        return
    fi
    echo "🚀 Starting Neo4j (first time)..."
    sudo -u "$NEO4J_USER" "$NEO4J_START_SCRIPT" start
    echo "⏳ Waiting for Neo4j to start..."
    for _ in $(seq 1 "$NEO4J_STARTUP_TIMEOUT"); do
        if curl -s "$NEO4J_NATIVE_URL" > /dev/null; then
            echo "✅ Neo4j is running"
            break
        fi
        sleep "$NEO4J_STARTUP_INTERVAL"
    done
}

stop_neo4j() {
    echo "🛑 Stopping Neo4j..."
    sudo -u "$NEO4J_USER" "$NEO4J_START_SCRIPT" stop || true
    sleep 2
}

extract_tenant_id() {
    if [[ ! -f "$CFG_PATH" ]]; then
        echo "❌ Error: config.toml not found at $CFG_PATH"
        exit 1
    fi
    TENANT_ID=$(grep -Ei 'tenantID|tenant_id' "$CFG_PATH" | cut -d '=' -f2 | tr -d ' "' || true)
    if [[ -z "$TENANT_ID" ]]; then
        echo "❌ tenantID missing in $CFG_PATH"
        exit 1
    fi
    echo "$TENANT_ID"
}

create_systemd_service() {
    echo "⚙️ Creating systemd service: $NEO4J_NATIVE_SERVICE_FILE"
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
}

update_path() {
    if ! grep -q "$NEO4J_BIN_DIR" "$BASHRC_FILE"; then
        echo "🔧 Updating PATH in $BASHRC_FILE"
        echo "export PATH=\$PATH:$NEO4J_BIN_DIR" >> "$BASHRC_FILE"
    fi
    source "$BASHRC_FILE"
}

# ==============================
# Main Execution
# ==============================

echo "JAVA_HOME is set to $JAVA_HOME"
download_neo4j
extract_and_symlink
create_user_and_permissions
start_neo4j_once
TENANT_ID=$(extract_tenant_id)
stop_neo4j
create_systemd_service
update_path

echo "🎉 Neo4j installation and configuration complete!"
echo "🔗 URL: $NEO4J_NATIVE_URL"
echo "👤 Username: neo4j (default password remains unchanged)"
echo "📦 Service: sudo systemctl status $NEO4J_NATIVE_SERVICE_NAME"

