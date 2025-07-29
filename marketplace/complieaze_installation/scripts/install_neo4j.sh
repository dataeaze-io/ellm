#!/bin/bash
set -euo pipefail

# ==============================
# Source Configuration File
# ==============================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTINGS_FILE="${SCRIPT_DIR}/settings.conf"

# Check if settings file exists
if [[ ! -f "$SETTINGS_FILE" ]]; then
    echo "❌ Error: Configuration file '$SETTINGS_FILE' not found!"
    echo "Please ensure settings.conf is in the same directory as this script."
    exit 1
fi

# Source the configuration
source "$SETTINGS_FILE"

# ==============================
# Additional Dynamic Configuration
# ==============================
# Auto-detect Docker binary if not found at default location
if [[ ! -x "$DOCKER_BIN" ]]; then
    DOCKER_BIN=$(command -v docker || echo "$DOCKER_BIN")
fi

# ==============================
# Logging Function
# ==============================
log_message() {
    local message="$1"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$timestamp] $message"
    
    # Also log to file if log file is configured
    if [[ -n "${NEO4J_LOG_FILE:-}" ]]; then
        echo "[$timestamp] $message" >> "$NEO4J_LOG_FILE"
    fi
}

# ==============================
# Load Tenant ID from Config
# ==============================
load_tenant_id() {
    log_message "Loading tenant ID from config file: $CONFIG_PATH"
    
    if [[ ! -f "$CONFIG_PATH" ]]; then
        log_message "❌ Error: Config file $CONFIG_PATH not found. Exiting Neo4j setup."
        exit 1
    fi

    TENANT_ID=$(grep 'tenant_id' "$CONFIG_PATH" | cut -d '=' -f2 | tr -d " '\"")

    if [[ -z "$TENANT_ID" ]]; then
        log_message "❌ Error: tenant_id is missing in $CONFIG_PATH. Exiting Neo4j setup."
        exit 1
    fi

    log_message "✅ Tenant ID (used as Neo4j password): $TENANT_ID"
}

# ==============================
# Docker Installation Check
# ==============================
check_docker_installation() {
    log_message "Checking Docker installation..."
    
    if ! command -v "$DOCKER_BIN" &> /dev/null; then
        log_message "⚠️ Docker not found. Installing Docker..."
        curl -fsSL https://get.docker.com | sh
        sudo usermod -aG docker "$USER"
        log_message "🔄 Docker installed. Please reboot or re-login to apply Docker group permissions."
        exit 0
    fi
    
    log_message "✅ Docker found at: $DOCKER_BIN"
}

# ==============================
# Ensure User Has Docker Group Access
# ==============================
check_docker_permissions() {
    log_message "Checking Docker group permissions..."
    
    if ! groups "$USER" | grep -q "\bdocker\b"; then
        log_message "⚠️ User '$USER' is not in the 'docker' group yet. Please reboot or log out and log in again."
        exit 0
    fi
    
    log_message "✅ User has Docker group permissions"
}

# ==============================
# Pull and Setup Neo4j Container
# ==============================
setup_neo4j_container() {
    log_message "Setting up Neo4j container..."
    
    # Pull Neo4j image
    log_message "⬇️ Pulling Neo4j Docker image: $NEO4J_IMAGE"
    "$DOCKER_BIN" pull "$NEO4J_IMAGE"

    # Remove old container if exists
    if "$DOCKER_BIN" ps -a --format '{{.Names}}' | grep -Eq "^${NEO4J_CONTAINER_NAME}$"; then
        log_message "🛑 Removing existing Neo4j container..."
        "$DOCKER_BIN" stop "$NEO4J_CONTAINER_NAME" || true
        "$DOCKER_BIN" rm "$NEO4J_CONTAINER_NAME" || true
    fi

    # Setup data directory
    log_message "📁 Setting up data directory: $NEO4J_DATA_DIR"
    sudo mkdir -p "$NEO4J_DATA_DIR"
    sudo chown -R 7474:7474 "$NEO4J_DATA_DIR"

    # Start Neo4j container
    log_message "🚀 Starting Neo4j container..."
    "$DOCKER_BIN" run -d \
        --name "$NEO4J_CONTAINER_NAME" \
        -p "$NEO4J_HTTP_PORT:7474" \
        -p "$NEO4J_BOLT_PORT:7687" \
        -v "$NEO4J_DATA_DIR:/data" \
        -e "NEO4J_AUTH=neo4j/$TENANT_ID" \
        --restart unless-stopped \
        "$NEO4J_IMAGE"
    
    log_message "✅ Neo4j container started successfully"
}

# ==============================
# Service Readiness Check
# ==============================
check_neo4j_readiness() {
    log_message "⏳ Waiting for Neo4j service to start..."
    log_message "Checking readiness at: $NEO4J_URL"
    
    for i in $(seq 1 "$NEO4J_READINESS_TIMEOUT"); do
        if curl -s "$NEO4J_URL" > /dev/null; then
            log_message "✅ Neo4j is up and running on $NEO4J_URL"
            return 0
        fi
        log_message "⏱️ Waiting... (attempt $i/$NEO4J_READINESS_TIMEOUT)"
        sleep "$NEO4J_READINESS_INTERVAL"
    done
    
    log_message "⚠️ Warning: Neo4j readiness check timed out after $NEO4J_READINESS_TIMEOUT attempts"
    return 1
}

# ==============================
# Systemd Service Setup
# ==============================
setup_systemd_service() {
    log_message "🛠️ Creating systemd service for Neo4j..."
    
    cat <<EOF | sudo tee "$NEO4J_SERVICE_FILE" > /dev/null
[Unit]
Description=Neo4j Docker Container
After=docker.service
Requires=docker.service

[Service]
Restart=always
ExecStart=$DOCKER_BIN start -a $NEO4J_CONTAINER_NAME
ExecStop=$DOCKER_BIN stop $NEO4J_CONTAINER_NAME

[Install]
WantedBy=multi-user.target
EOF

    log_message "📝 Systemd service file created: $NEO4J_SERVICE_FILE"
    
    sudo systemctl daemon-reload
    sudo systemctl enable "$NEO4J_SERVICE_NAME"
    sudo systemctl start "$NEO4J_SERVICE_NAME"
    
    log_message "✅ Systemd service '$NEO4J_SERVICE_NAME' configured and started"
}

# ==============================
# Main Function
# ==============================
main() {
    log_message "🚀 Starting Neo4j Docker setup script"
    log_message "Configuration loaded from: $SETTINGS_FILE"
    log_message "Neo4j version: $NEO4J_VERSION"
    log_message "Container name: $NEO4J_CONTAINER_NAME"
    log_message "HTTP port: $NEO4J_HTTP_PORT"
    log_message "Bolt port: $NEO4J_BOLT_PORT"
    log_message "Data directory: $NEO4J_DATA_DIR"
    
    # Load tenant ID
    load_tenant_id
    
    # Check Docker installation and permissions
    check_docker_installation
    check_docker_permissions
    
    # Setup Neo4j container
    setup_neo4j_container
    
    # Check if Neo4j is ready
    check_neo4j_readiness
    
    # Setup systemd service
    setup_systemd_service
    
    log_message "🎉 Neo4j Docker-based setup completed successfully."
    log_message "Neo4j Web Interface: $NEO4J_URL"
    log_message "Username: neo4j"
    log_message "Password: $TENANT_ID"
}

# ==============================
# Script Execution
# ==============================
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi