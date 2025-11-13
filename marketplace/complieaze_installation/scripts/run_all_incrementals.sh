#!/bin/bash

# =========================================================
# Script: run_all_incremental.sh
# Purpose: Sequentially execute incremental ingestion for all regulators.
# =========================================================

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

LOG_DIR="${AZURE_HOME}/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="${LOG_DIR}/all_regulator_general.log"

# ==============================
# Logging Function
# ==============================
log() {
    echo "$1" | tee -a "$LOG_FILE"
}

# ==============================
# Validate Required Variables
# ==============================
validate_env() {
    local required_vars=("AZURE_HOME" "SCRIPTS_PATH" "CONFIG_DIR" "CONFIG_PATH")
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var:-}" ]]; then
            log "❌ Error: Required variable '$var' is missing in settings.conf"
            exit 1
        fi
    done

    if [[ ! -f "$CONFIG_PATH" ]]; then
        log "❌ Error: CONFIG_PATH file '$CONFIG_PATH' does not exist."
        exit 1
    fi
}

# ==============================
# Extract Regulators Dynamically
# ==============================
extract_regulators() {
    RAW_REGULATORS=$(grep -E '^PUBLIC_REGULATORS' "$CONFIG_PATH" | cut -d '=' -f2- | tr -d '[]" ' | tr ',' ' ')
    if [[ -z "$RAW_REGULATORS" ]]; then
        log "❌ Error: PUBLIC_REGULATORS not found or empty in $CONFIG_PATH"
        exit 1
    fi

    read -r -a REG_ORDER <<< "$RAW_REGULATORS"
    declare -gA REGULATORS
    for reg in "${REG_ORDER[@]}"; do
        # Convert to lowercase to match config filenames
        local reg_lower
        reg_lower=$(echo "$reg" | tr '[:upper:]' '[:lower:]')
        REGULATORS["$reg"]="${CONFIG_DIR}/${reg_lower}_data_ingestion_config.toml"
    done

    log "✅ Found regulators: ${REG_ORDER[*]}"
}

# ==============================
# Run Incremental Ingestion
# ==============================
run_incremental_ingestion() {
    for reg in "${REG_ORDER[@]}"; do
        log "----------------------------------------------------------"
        log "▶️  Starting ingestion for: $reg - $(date)"
        log "----------------------------------------------------------"

        local config_path="${REGULATORS[$reg]}"

        if [[ ! -f "$config_path" ]]; then
            log "❌ Config file missing for regulator: $reg ($config_path)"
            continue
        fi

        bash "$SCRIPTS_PATH/incremental_data_ingestion.sh" "$reg" "$config_path" >> "$LOG_FILE" 2>&1
        local exit_code=$?

        # Send recent log output to journald (Cockpit Logs)
        if [[ -f "$AZURE_HOME/logs/${reg,,}pipeline$(date +%Y%m%d).log" ]]; then
            /usr/bin/logger -t "pipeline_${reg,,}" --file "$AZURE_HOME/logs/${reg,,}pipeline$(date +%Y%m%d).log"
        else
            /usr/bin/logger -t "pipeline_${reg,,}" "No regulator-specific log found for $reg."
        fi

        if [[ $exit_code -eq 0 ]]; then
            log "✅ Completed ingestion for: $reg - $(date)"
        else
            log "❌ Failed ingestion for: $reg (exit code $exit_code) - $(date)"
        fi
        log ""
    done
}

# ==============================
# Main Execution
# ==============================
log "=========================================================="
log "🚀 Starting all incremental ingestions - $(date)"
log "=========================================================="

validate_env
extract_regulators
run_incremental_ingestion

log "=========================================================="
log "🎯 All incremental data ingestions completed - $(date)"
log "=========================================================="

