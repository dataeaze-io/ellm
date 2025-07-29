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
# Logging Function
# ==============================
log_message() {
    local message="$1"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$timestamp] $message"
    
    # Also log to file if log file is configured
    if [[ -n "${NEO4J_NATIVE_LOG_FILE:-}" ]]; then
        echo "[$timestamp] $message" >> "$NEO4J_NATIVE_LOG_FILE"
    fi
}

# ==============================
# Install Java and System Dependencies
# ==============================
install_java_and_dependencies() {
    log_message "📦 Installing Java and system dependencies..."
    
    # Update package list
    log_message "Updating package list..."
    sudo apt-get update
    
    # Install OpenJDK
    log_message "Installing $JAVA_VERSION..."
    sudo apt-get install -y "$JAVA_VERSION"
    
    # Install aria2c if not present
    if ! command -v aria2c &> /dev/null; then
        log_message "Installing aria2c for faster downloads..."
        sudo apt-get install -y aria2
    fi
    
    log_message "✅ Java and dependencies installed successfully"
}

# ==============================
# Setup Java Environment
# ==============================
setup_java_environment() {
    log_message "☕ Setting up Java environment..."
    
    # Set JAVA_HOME and PATH for Neo4j CLI tools
    export JAVA_HOME=$(dirname $(dirname $(readlink -f $(which java))))
    export PATH=$JAVA_HOME/bin:$PATH
    
    log_message "JAVA_HOME is set to: $JAVA_HOME"
    log_message "Java version: $(java -version 2>&1 | head -n 1)"
}

# ==============================
# Download Neo4j Package
# ==============================
download_neo4j() {
    log_message "⬇️ Downloading Neo4j package..."
    log_message "Download URL: $NEO4J_DOWNLOAD_URL"
    log_message "Target path: $NEO4J_DOWNLOAD_PATH"
    
    # Remove existing file if present
    if [[ -f "$NEO4J_DOWNLOAD_PATH" ]]; then
        log_message "Removing existing download file..."
        rm -f "$NEO4J_DOWNLOAD_PATH"
    fi
    
    # Download with aria2c
    if aria2c -c -x "$ARIA2C_CONNECTIONS" -s "$ARIA2C_SEGMENTS" \
              -d "$(dirname "$NEO4J_DOWNLOAD_PATH")" \
              -o "$(basename "$NEO4J_DOWNLOAD_PATH")" \
              "$NEO4J_DOWNLOAD_URL"; then
        log_message "✅ Neo4j package downloaded successfully"
    else
        log_message "❌ Failed to download Neo4j package"
        exit 1
    fi
}

# ==============================
# Extract and Install Neo4j
# ==============================
extract_and_install_neo4j() {
    log_message "📁 Extracting and installing Neo4j..."
    
    # Extract the downloaded tarball
    log_message "Extracting to $NEO4J_INSTALL_DIR..."
    sudo tar -xzf "$NEO4J_DOWNLOAD_PATH" -C "$NEO4J_INSTALL_DIR/"
    
    # Create symlink for easy access (remove existing first)
    if [[ -L "$NEO4J_SYMLINK_PATH" ]]; then
        log_message "Removing existing symlink..."
        sudo rm -f "$NEO4J_SYMLINK_PATH"
    fi
    
    log_message "Creating symlink: $NEO4J_SYMLINK_PATH -> $NEO4J_EXTRACTED_DIR"
    sudo ln -s "$NEO4J_EXTRACTED_DIR" "$NEO4J_SYMLINK_PATH"
    
    log_message "✅ Neo4j extracted and installed successfully"
}

# ==============================
# Setup Neo4j User and Group
# ==============================
setup_neo4j_user() {
    log_message "👤 Setting up Neo4j user and group..."
    
    # Create neo4j group if it doesn't exist
    if ! getent group "$NEO4J_GROUP" > /dev/null; then
        log_message "Creating group: $NEO4J_GROUP"
        sudo groupadd "$NEO4J_GROUP"
    else
        log_message "Group $NEO4J_GROUP already exists"
    fi
    
    # Create neo4j user if it doesn't exist
    if ! getent passwd "$NEO4J_USER" > /dev/null; then
        log_message "Creating user: $NEO4J_USER"
        sudo useradd -g "$NEO4J_GROUP" -s /bin/bash "$NEO4J_USER"
    else
        log_message "User $NEO4J_USER already exists"
    fi
    
    # Change ownership of Neo4j directory
    log_message "Setting ownership of Neo4j directory..."
    sudo chown -R "$NEO4J_USER:$NEO4J_GROUP" "$NEO4J_EXTRACTED_DIR"
    
    log_message "✅ Neo4j user and group setup completed"
}

# ==============================
# Load Tenant ID from Config
# ==============================
load_tenant_id() {
    log_message "🔑 Loading tenant ID from config file..."
    log_message "Config file: $CFG_PATH"
    
    if [[ ! -f "$CFG_PATH" ]]; then
        log_message "❌ Error: Config file $CFG_PATH not found"
        exit 1
    fi
    
    # Try different possible field names
    TENANT_ID=$(grep -E '(tenantID|tenant_id)' "$CFG_PATH" | cut -d '"' -f2 2>/dev/null || true)
    
    # If not found with quotes, try with equals
    if [[ -z "$TENANT_ID" ]]; then
        TENANT_ID=$(grep -E '(tenantID|tenant_id)' "$CFG_PATH" | cut -d '=' -f2 | tr -d " '\"" 2>/dev/null || true)
    fi
    
    if [[ -z "$TENANT_ID" ]]; then
        log_message "❌ Error: tenantID is missing in the config file. Exiting Neo4j setup."
        exit 1
    fi
    
    log_message "✅ tenantID (used as Neo4j password): $TENANT_ID"
}

# ==============================
# Check if Neo4j is Running
# ==============================
check_neo4j_running() {
    if pgrep -f "neo4j" > /dev/null; then
        log_message "ℹ️ Neo4j is already running"
        return 0
    else
        log_message "Neo4j is not currently running"
        return 1
    fi
}

# ==============================
# Start Neo4j and Wait for Readiness
# ==============================
start_neo4j_and_wait() {
    log_message "🚀 Starting Neo4j..."
    
    if ! check_neo4j_running; then
        sudo -u "$NEO4J_USER" "$NEO4J_START_SCRIPT" start
        
        # Wait for Neo4j to fully start
        log_message "⏳ Waiting for Neo4j to fully start..."
        for i in $(seq 1 "$NEO4J_STARTUP_TIMEOUT"); do
            if curl -s "$NEO4J_NATIVE_URL" > /dev/null; then
                log_message "✅ Neo4j is up and running!"
                break
            fi
            log_message "⏱️ Waiting... (attempt $i/$NEO4J_STARTUP_TIMEOUT)"
            sleep "$NEO4J_STARTUP_INTERVAL"
        done
        
        # Verify it's actually running
        if ! curl -s "$NEO4J_NATIVE_URL" > /dev/null; then
            log_message "⚠️ Warning: Neo4j startup verification failed"
        fi
    fi
}

# ==============================
# Stop Neo4j
# ==============================
stop_neo4j() {
    log_message "🛑 Stopping Neo4j..."
    sudo -u "$NEO4J_USER" "$NEO4J_START_SCRIPT" stop || true
    sleep 2
}

# ==============================
# Create Systemd Service
# ==============================
create_systemd_service() {
    log_message "🛠️ Creating systemd service for Neo4j..."
    
    cat << EOF | sudo tee "$NEO4J_NATIVE_SERVICE_FILE" > /dev/null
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

    log_message "📝 Systemd service file created: $NEO4J_NATIVE_SERVICE_FILE"
    
    # Reload systemd and enable the service
    sudo systemctl daemon-reload
    sudo systemctl enable "$NEO4J_NATIVE_SERVICE_NAME"
    
    log_message "✅ Systemd service configured and enabled"
}

# ==============================
# Start Neo4j Service
# ==============================
start_neo4j_service() {
    log_message "🚀 Starting Neo4j service..."
    
    sudo systemctl start "$NEO4J_NATIVE_SERVICE_NAME"
    
    # Wait for the service to fully start
    log_message "⏳ Waiting for Neo4j service to fully start..."
    for i in $(seq 1 "$NEO4J_STARTUP_TIMEOUT"); do
        if curl -s "$NEO4J_NATIVE_URL" > /dev/null; then
            log_message "✅ Neo4j service is up and running!"
            break
        fi
        log_message "⏱️ Waiting... (attempt $i/$NEO4J_STARTUP_TIMEOUT)"
        sleep "$NEO4J_STARTUP_INTERVAL"
    done
}

# ==============================
# Update System PATH
# ==============================
update_system_path() {
    log_message "🛤️ Updating system PATH..."
    
    # Add /opt/neo4j/bin to the system PATH if not already present
    if ! grep -q "$NEO4J_BIN_DIR" "$BASHRC_FILE"; then
        log_message "Adding $NEO4J_BIN_DIR to system PATH..."
        echo "export PATH=\$PATH:$NEO4J_BIN_DIR" >> "$BASHRC_FILE"
        log_message "✅ PATH updated in $BASHRC_FILE"
    else
        log_message "ℹ️ $NEO4J_BIN_DIR already in PATH"
    fi
    
    # Source the updated .bashrc
    log_message "Sourcing $BASHRC_FILE..."
    source "$BASHRC_FILE" || true
    log_message "Current PATH: $PATH"
}

# ==============================
# Change Neo4j Password
# ==============================
change_neo4j_password() {
    log_message "🔐 Changing Neo4j default password..."
    
    # Wait a bit for the service to be fully ready
    sleep 5
    
    if "$CYPHER_SHELL_SCRIPT" -u neo4j -p "$NEO4J_DEFAULT_PASSWORD" --database=system \
       "ALTER CURRENT USER SET PASSWORD FROM '$NEO4J_DEFAULT_PASSWORD' TO '$TENANT_ID';"; then
        log_message "✅ Password changed successfully"
    else
        log_message "❌ Failed to change Neo4j password. Please check logs or retry manually"
        log_message "You can manually change the password using:"
        log_message "$CYPHER_SHELL_SCRIPT -u neo4j -p $NEO4J_DEFAULT_PASSWORD --database=system"
        log_message "Then run: ALTER CURRENT USER SET PASSWORD FROM '$NEO4J_DEFAULT_PASSWORD' TO '$TENANT_ID';"
    fi
}

# ==============================
# Cleanup Function
# ==============================
cleanup() {
    log_message "🧹 Cleaning up..."
    
    # Remove downloaded tarball
    if [[ -f "$NEO4J_DOWNLOAD_PATH" ]]; then
        log_message "Removing downloaded tarball..."
        rm -f "$NEO4J_DOWNLOAD_PATH"
    fi
}

# ==============================
# Main Function
# ==============================
main() {
    log_message "🚀 Starting Neo4j native installation script"
    log_message "Configuration loaded from: $SETTINGS_FILE"
    log_message "Neo4j version: $NEO4J_NATIVE_VERSION"
    log_message "Installation directory: $NEO4J_INSTALL_DIR"
    log_message "Service name: $NEO4J_NATIVE_SERVICE_NAME"
    
    # Install dependencies
    install_java_and_dependencies
    setup_java_environment
    
    # Download and install Neo4j
    download_neo4j
    extract_and_install_neo4j
    setup_neo4j_user
    
    # Load configuration
    load_tenant_id
    
    # Initial startup to set up Neo4j
    start_neo4j_and_wait
    stop_neo4j
    
    # Setup service
    create_systemd_service
    start_neo4j_service
    
    # Configure system
    update_system_path
    change_neo4j_password
    
    # Cleanup
    cleanup
    
    log_message "🎉 Neo4j native installation and setup completed successfully!"
    log_message "Neo4j Web Interface: $NEO4J_NATIVE_URL"
    log_message "Username: neo4j"
    log_message "Password: $TENANT_ID"
    log_message "Service status: sudo systemctl status $NEO4J_NATIVE_SERVICE_NAME"
}

# ==============================
# Script Execution
# ==============================
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi