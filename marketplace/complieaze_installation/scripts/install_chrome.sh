#!/bin/bash
# Script to install a specific version of Google Chrome
# Tested for Debian-based Linux systems.
# Uses external configuration file for settings

# Get the directory of the current script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Source the configuration file
CONFIG_FILE="${SCRIPT_DIR}/settings.conf"
if [[ ! -f "$CONFIG_FILE" ]]; then
    echo "Error: Configuration file '$CONFIG_FILE' not found!"
    echo "Please ensure chrome_install.conf is in the same directory as this script."
    exit 1
fi

source "$CONFIG_FILE"

# Function to log messages (optional logging)
log_message() {
    local message="$1"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$timestamp] $message"
    
    # If log directory exists and is writable, also log to file
    if [[ -d "$LOG_DIR" && -w "$LOG_DIR" ]]; then
        echo "[$timestamp] $message" >> "$INSTALL_LOG"
    fi
}

# Function to download with retry logic
download_with_retry() {
    local url="$1"
    local output="$2"
    local retries=0
    
    while [[ $retries -lt $MAX_RETRIES ]]; do
        log_message "Attempt $((retries + 1)) of $MAX_RETRIES: Downloading from $url"
        
        if wget --timeout="$DOWNLOAD_TIMEOUT" -O "$output" "$url"; then
            log_message "Download successful"
            return 0
        else
            retries=$((retries + 1))
            if [[ $retries -lt $MAX_RETRIES ]]; then
                log_message "Download failed, retrying in 5 seconds..."
                sleep 5
            fi
        fi
    done
    
    log_message "Download failed after $MAX_RETRIES attempts"
    return 1
}

# Function to verify prerequisites
check_prerequisites() {
    log_message "Checking prerequisites..."
    
    # Check if running on Debian-based system
    if ! command -v dpkg &> /dev/null; then
        log_message "Error: This script requires a Debian-based system with dpkg"
        exit 1
    fi
    
    # Check if wget is available
    if ! command -v wget &> /dev/null; then
        log_message "Error: wget is required but not installed"
        exit 1
    fi
    
    # Check if sudo is available
    if ! command -v sudo &> /dev/null; then
        log_message "Error: sudo is required but not available"
        exit 1
    fi
    
    # Create temp directory if it doesn't exist
    if [[ ! -d "$TEMP_DIR" ]]; then
        log_message "Creating temporary directory: $TEMP_DIR"
        mkdir -p "$TEMP_DIR"
    fi
    
    log_message "Prerequisites check completed successfully"
}

# Function to clean up temporary files
cleanup() {
    log_message "Cleaning up temporary files..."
    if [[ -f "$TEMP_DEB" ]]; then
        rm -f "$TEMP_DEB"
        log_message "Removed temporary file: $TEMP_DEB"
    fi
}

# Function to install Google Chrome
install_chrome() {
    log_message "Starting Google Chrome installation (version: $CHROME_VERSION)"
    
    # Check prerequisites
    check_prerequisites
    
    # Download Chrome
    log_message "Downloading Google Chrome version $CHROME_VERSION..."
    if ! download_with_retry "$CHROME_DEB_URL" "$TEMP_DEB"; then
        log_message "Failed to download Google Chrome. Please check the version or URL."
        cleanup
        exit 1
    fi
    
    # Verify download
    if [[ ! -f "$TEMP_DEB" ]] || [[ ! -s "$TEMP_DEB" ]]; then
        log_message "Error: Downloaded file is missing or empty"
        cleanup
        exit 1
    fi
    
    log_message "Installing Google Chrome..."
    if ! sudo dpkg -i "$TEMP_DEB"; then
        log_message "dpkg installation encountered issues, attempting to fix dependencies..."
        
        log_message "Fixing dependencies..."
        if ! sudo apt-get -f install -y; then
            log_message "Error: Failed to fix dependencies"
            cleanup
            exit 1
        fi
    fi
    
    # Clean up temporary files
    cleanup
    
    # Verify installation
    log_message "Installation complete. Verifying version..."
    if command -v google-chrome &> /dev/null; then
        INSTALLED_VERSION=$(google-chrome --version)
        log_message "Successfully installed: $INSTALLED_VERSION"
    else
        log_message "Warning: google-chrome command not found in PATH"
    fi
    
    log_message "Google Chrome installation completed successfully"
}

# Set up trap for cleanup on script exit
trap cleanup EXIT

# Main execution
main() {
    log_message "Chrome installation script started"
    log_message "Configuration loaded from: $CONFIG_FILE"
    log_message "Target version: $CHROME_VERSION"
    log_message "Download URL: $CHROME_DEB_URL"
    
    install_chrome
    
    log_message "Chrome installation script finished"
}

# Run the installation if script is executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi