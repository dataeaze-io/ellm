#!/bin/bash
set -euo pipefail

# ==============================
# Configurable Variables
# ==============================
CONFIG_FILE="/home/azureuser/config.toml"
DOCKER_BIN=$(command -v docker || echo "/usr/bin/docker")
NEO4J_VERSION="5.24.2"
NEO4J_CONTAINER_NAME="neo4j"
NEO4J_HTTP_PORT="7474"
NEO4J_BOLT_PORT="7687"
NEO4J_DATA_DIR="/var/lib/neo4j/data"
NEO4J_IMAGE="neo4j:${NEO4J_VERSION}"

# ==============================
# Load Tenant ID from Config
# ==============================
TENANT_ID=$(grep 'tenant_id' "$CONFIG_FILE" | cut -d '=' -f2 | tr -d " '\"")

if [[ -z "$TENANT_ID" ]]; then
    echo "❌ Error: tenant_id is missing in $CONFIG_FILE. Exiting Neo4j setup."
    exit 1
fi

echo "✅ Tenant ID (used as Neo4j password): $TENANT_ID"

# ==============================
# Docker Installation Check
# ==============================
if ! command -v $DOCKER_BIN &> /dev/null; then
    echo "⚠️ Docker not found. Installing Docker..."
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker "$USER"
    echo "🔄 Docker installed. Please reboot or re-login to apply Docker group permissions."
    exit 0
fi

# ==============================
# Ensure User Has Docker Group Access
# ==============================
if ! groups "$USER" | grep -q "\bdocker\b"; then
    echo "⚠️ User '$USER' is not in the 'docker' group yet. Please reboot or log out and log in again."
    exit 0
fi

# ==============================
# Pull and Setup Neo4j Container
# ==============================
echo "⬇️ Pulling Neo4j Docker image: $NEO4J_IMAGE"
$DOCKER_BIN pull $NEO4J_IMAGE

# Remove old container if exists
if $DOCKER_BIN ps -a --format '{{.Names}}' | grep -Eq "^${NEO4J_CONTAINER_NAME}$"; then
    echo "🛑 Removing existing Neo4j container..."
    $DOCKER_BIN stop $NEO4J_CONTAINER_NAME || true
    $DOCKER_BIN rm $NEO4J_CONTAINER_NAME || true
fi

# Setup data directory
sudo mkdir -p "$NEO4J_DATA_DIR"
sudo chown -R 7474:7474 "$NEO4J_DATA_DIR"

# Start Neo4j container
echo "🚀 Starting Neo4j container..."
$DOCKER_BIN run -d \
    --name $NEO4J_CONTAINER_NAME \
    -p $NEO4J_HTTP_PORT:7474 \
    -p $NEO4J_BOLT_PORT:7687 \
    -v $NEO4J_DATA_DIR:/data \
    -e NEO4J_AUTH="neo4j/$TENANT_ID" \
    --restart unless-stopped \
    $NEO4J_IMAGE

# ==============================
# Service Readiness Check
# ==============================
NEO4J_URL="http://localhost:${NEO4J_HTTP_PORT}/"
echo "⏳ Waiting for Neo4j service to start..."
for i in {1..30}; do
    if curl -s "$NEO4J_URL" > /dev/null; then
        echo "✅ Neo4j is up and running on $NEO4J_URL"
        break
    fi
    echo "⏱️ Waiting..."
    sleep 2
done

# ==============================
# Systemd Service Setup
# ==============================
echo "🛠️ Creating systemd service for Neo4j..."
cat <<EOF | sudo tee /etc/systemd/system/neo4j-docker.service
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

sudo systemctl daemon-reload
sudo systemctl enable neo4j-docker
sudo systemctl start neo4j-docker

echo "🎉 Neo4j Docker-based setup completed successfully."
