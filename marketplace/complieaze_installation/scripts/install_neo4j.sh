#!/bin/bash
set -euo pipefail

CONFIG_FILE="/home/azureuser/config.toml"
TENANT_ID=$(grep 'tenant_id' "$CONFIG_FILE" | cut -d '=' -f2 | tr -d " '\"")

if [[ -z "$TENANT_ID" ]]; then
    echo "Error: tenant_id is missing in the config.toml file. Exiting Neo4j setup."
    exit 1
fi

echo "tenant_id (used as Neo4j password): $TENANT_ID"

# Ensure Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Docker not found. Installing Docker..."
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker "$USER"
    echo "Docker installed. Please reboot or re-login to apply Docker group permissions."
    echo "Exiting early. Re-run this script after reboot."
    exit 0
fi

# Check if user is in docker group
if ! groups "$USER" | grep -q "\bdocker\b"; then
    echo "User '$USER' is not in the 'docker' group yet. Please reboot or log out and log in again."
    echo "Exiting to allow Docker permissions to take effect."
    exit 0
fi

# Define container settings
NEO4J_VERSION="5.24.2"
NEO4J_IMAGE="neo4j:$NEO4J_VERSION"
NEO4J_CONTAINER_NAME="neo4j"
NEO4J_DATA_DIR="/var/lib/neo4j/data"

echo "Pulling Neo4j Docker image: $NEO4J_IMAGE"
docker pull $NEO4J_IMAGE

# Remove existing container if it exists
if docker ps -a --format '{{.Names}}' | grep -Eq "^${NEO4J_CONTAINER_NAME}$"; then
    echo "Removing existing Neo4j container..."
    docker stop $NEO4J_CONTAINER_NAME || true
    docker rm $NEO4J_CONTAINER_NAME || true
fi

# Create volume directory
sudo mkdir -p $NEO4J_DATA_DIR
sudo chown -R 7474:7474 $NEO4J_DATA_DIR

# Start the container manually (for systemd compatibility)
echo "Starting Neo4j Docker container..."
docker run -d \
    --name $NEO4J_CONTAINER_NAME \
    -p 7474:7474 -p 7687:7687 \
    -v $NEO4J_DATA_DIR:/data \
    -e NEO4J_AUTH="neo4j/$TENANT_ID" \
    --restart unless-stopped \
    $NEO4J_IMAGE

# Wait for readiness
echo "Waiting for Neo4j service to fully start..."
for i in {1..30}; do
    if curl -s http://localhost:7474/ > /dev/null; then
        echo "Neo4j is up and running!"
        break
    fi
    echo "Waiting..."
    sleep 2
done

# Optional PATH fix
if ! grep -q "/usr/local/bin" ~/.bashrc; then
    echo 'export PATH=$PATH:/usr/local/bin' >> ~/.bashrc
    source ~/.bashrc
fi

# Create a systemd service for managing Neo4j Docker container
echo "Creating systemd service for Neo4j Docker container..."
cat <<EOF | sudo tee /etc/systemd/system/neo4j-docker.service
[Unit]
Description=Neo4j Docker Container
After=docker.service
Requires=docker.service

[Service]
Restart=always
ExecStart=/usr/bin/docker start -a $NEO4J_CONTAINER_NAME
ExecStop=/usr/bin/docker stop $NEO4J_CONTAINER_NAME

[Install]
WantedBy=multi-user.target
EOF

# Enable and start the service
sudo systemctl daemon-reload
sudo systemctl enable neo4j-docker
sudo systemctl start neo4j-docker

echo "Neo4j Docker-based installation and service setup completed successfully."

