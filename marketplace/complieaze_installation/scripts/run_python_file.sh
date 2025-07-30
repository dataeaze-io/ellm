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
    if [[ -n "${PYTHON_EXECUTION_LOG:-}" ]]; then
        echo "[$timestamp] $message" >> "$PYTHON_EXECUTION_LOG"
    fi
}

# ==============================
# Validate Python Environment
# ==============================
validate_python_environment() {
    log_message "Validating Python environment..."
    log_message "Virtual environment path: $VENV_PATH"
    log_message "Python binary path: $VENV_PYTHON"
    
    # Check if virtual environment directory exists
    if [[ ! -d "$VENV_PATH" ]]; then
        log_message "❌ Virtual environment directory not found at $VENV_PATH"
        exit 1
    fi
    
    # Check if Python binary exists and is executable
    if [[ ! -x "$VENV_PYTHON" ]]; then
        log_message "❌ Python binary not found or not executable at $VENV_PYTHON"
        exit 1
    fi
    
    log_message "✅ Using Python from: $VENV_PYTHON"
    
    # Display Python version for verification
    local python_version
    python_version=$("$VENV_PYTHON" --version 2>&1)
    log_message "Python version: $python_version"
}

# ==============================
# Validate Script Files
# ==============================
validate_script_files() {
    log_message "Validating Python script files..."
    
    local scripts=("$UPDATE_CONFIG_SCRIPT" "$USERTEXTDB_CREATION_SCRIPT")
    
    for script in "${scripts[@]}"; do
        if [[ ! -f "$script" ]]; then
            log_message "❌ Python script not found: $script"
            exit 1
        fi
        log_message "✅ Found script: $script"
    done
}

# ==============================
# Execute Python Script with Timeout
# ==============================
execute_python_script() {
    local script_path="$1"
    local script_name="$(basename "$script_path")"
    
    log_message "🐍 Executing $script_name..."
    log_message "Script path: $script_path"
    
    # Execute with timeout if specified
    if [[ "${PYTHON_SCRIPT_TIMEOUT:-0}" -gt 0 ]]; then
        log_message "Using timeout: ${PYTHON_SCRIPT_TIMEOUT} seconds"
        if timeout "$PYTHON_SCRIPT_TIMEOUT" "$VENV_PYTHON" "$script_path"; then
            log_message "✅ $script_name completed successfully"
        else
            local exit_code=$?
            if [[ $exit_code -eq 124 ]]; then
                log_message "❌ $script_name timed out after ${PYTHON_SCRIPT_TIMEOUT} seconds"
            else
                log_message "❌ $script_name failed with exit code: $exit_code"
            fi
            exit $exit_code
        fi
    else
        # Execute without timeout
        if "$VENV_PYTHON" "$script_path"; then
            log_message "✅ $script_name completed successfully"
        else
            local exit_code=$?
            log_message "❌ $script_name failed with exit code: $exit_code"
            exit $exit_code
        fi
    fi
}

# ==============================
# Main Execution Function
# ==============================
main() {
    log_message "🚀 Starting Python scripts execution"
    log_message "Configuration loaded from: $SETTINGS_FILE"
    log_message "Scripts directory: $PYTHON_SCRIPTS_PATH"
    log_message "Virtual environment: $VENV_PATH"
    
    # Validate environment and scripts
    validate_python_environment
    validate_script_files
    
    # Execute scripts in order
    log_message "📋 Executing Python scripts in sequence..."
    
    execute_python_script "$UPDATE_CONFIG_SCRIPT"
    execute_python_script "$USERTEXTDB_CREATION_SCRIPT"
    
    log_message "🎉 All Python scripts executed successfully"
    log_message "Execution completed at: $(date '+%Y-%m-%d %H:%M:%S')"
}

# ==============================
# Error Handling
# ==============================
cleanup() {
    local exit_code=$?
    if [[ $exit_code -ne 0 ]]; then
        log_message "❌ Script execution failed with exit code: $exit_code"
    fi
}

# Set up trap for cleanup
trap cleanup EXIT

# ==============================
# Script Execution
# ==============================
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi