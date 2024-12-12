#!/bin/bash

# Update package list
sudo apt update

# Install OpenJDK 17
sudo apt install -y openjdk-17-jdk

# Download Neo4j package
wget -O "/home/azureuser/neo4j-community-5.24.2-unix.tar.gz" "https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/neo4j-community-5.24.2-unix.tar.gz?sp=r&st=2024-11-17T06:16:00Z&se=2025-02-01T14:16:00Z&spr=https&sv=2022-11-02&sr=b&sig=tY1kV5NTonejr7LXyK2bEjdfr63GdBNKC9%2F7L%2Ba1%2Fzc%3D"

# Extract the downloaded tarball
sudo tar -xzf /home/azureuser/neo4j-community-5.24.2-unix.tar.gz -C /opt/

# Create a symlink for easy access
sudo ln -s /opt/neo4j-community-5.24.2 /opt/neo4j

# Create neo4j group and user
sudo groupadd neo4j
sudo useradd -g neo4j -s /bin/bash neo4j

# Change ownership of Neo4j directory
sudo chown -R neo4j:neo4j /opt/neo4j-community-5.24.2

# Check if Neo4j is already running
if pgrep -f "neo4j" > /dev/null; then
    echo "Neo4j is already running."
else
    # Start Neo4j for the first time to set up the initial password
    echo "Starting Neo4j..."
    sudo -u neo4j /opt/neo4j/bin/neo4j start

    # Wait for Neo4j to fully start
    echo "Waiting for Neo4j to fully start..."
    for i in {1..30}; do
        if curl -s http://localhost:7474/; then
            echo "Neo4j is up and running!"
            break
        fi
        echo "Waiting..."
        sleep 2
    done
fi

# Change Neo4j password
# /opt/neo4j/bin/cypher-shell -u neo4j -p neo4j --change-password <<< $'Password@123\nPassword@123'
# /opt/neo4j/bin/cypher-shell -u neo4j -p neo4j --database=system "ALTER CURRENT USER SET PASSWORD FROM 'neo4j' TO 'Password@123';"

Stop Neo4j
sudo -u neo4j /opt/neo4j/bin/neo4j stop

# Create a system service for Neo4j
cat << EOF | sudo tee /etc/systemd/system/neo4j.service
[Unit]
Description=Neo4j Graph Database
After=network.target

[Service]
Type=simple
ExecStart=/opt/neo4j/bin/neo4j console
ExecStop=/opt/neo4j/bin/neo4j stop
User=neo4j
Group=neo4j
Restart=always
LimitNOFILE=40000

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd and enable the service to start on boot
sudo systemctl daemon-reload
sudo systemctl enable neo4j

# Start the Neo4j service
sudo systemctl start neo4j

# Wait for the Neo4j service to fully start
echo "Waiting for Neo4j service to fully start..."
for i in {1..30}; do
    if curl -s http://localhost:7474/; then
        echo "Neo4j service is up and running!"
        break
    fi
    echo "Waiting..."
    sleep 2
done

# Ensure the service is running
# sudo systemctl status neo4j

/opt/neo4j/bin/cypher-shell -u neo4j -p neo4j --database=system "ALTER CURRENT USER SET PASSWORD FROM 'neo4j' TO 'Password@123';"
