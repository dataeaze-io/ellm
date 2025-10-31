#!/bin/bash
set -euo pipefail

# ==============================
# Global Configuration
# ==============================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="$SCRIPT_DIR/settings.conf"

if [[ ! -f "$CONFIG_FILE" ]]; then
    echo "❌ Error: Configuration file '$CONFIG_FILE' not found!"
    echo "💡 Please ensure settings.conf exists in the same directory as this script."
    exit 1
fi

source "$CONFIG_FILE"
CURRENT_LOG_FILE="$DATAPIPELINE_CRON_LOG_FILE"

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') | $1" | tee -a "$CURRENT_LOG_FILE"
}

# ==============================
# Function 1: Validate Configuration
# ==============================
validate_config() {
    log "📋 Reading regulators from $CONFIG_PATH..."

    if [[ ! -f "$CONFIG_PATH" ]]; then
        log "❌ Config file not found at $CONFIG_PATH"
        exit 1
    fi

    RAW_REGULATORS=$(grep "^PUBLIC_REGULATORS" "$CONFIG_PATH" | cut -d '=' -f2- | tr -d '[]" ')
    if [[ -z "$RAW_REGULATORS" ]]; then
        log "❌ PUBLIC_REGULATORS not found in config file"
        exit 1
    fi

    IFS=',' read -r -a REGULATORS <<< "$RAW_REGULATORS"
    log "✅ Found regulators: ${REGULATORS[*]}"
}

# ==============================
# Function 2: Verify Virtual Environment
# ==============================
verify_virtual_env() {
    log "🔍 Verifying virtual environment and installed packages..."

    if [[ ! -d "$VENV_PATH" ]]; then
        log "❌ Virtual environment not found at $VENV_PATH"
        exit 1
    fi

    sudo -u "$WEBAPP_USER" HOME="$AZURE_HOME" bash -c "
      export PATH=\$HOME/.local/bin:\$PATH
      cd \"$SCRIPTS_PATH\"
      source \"$VENV_PATH/bin/activate\"
      echo '🔍 Checking if complieaze_data_ingestion command is available...'
      if command -v complieaze_data_ingestion >/dev/null 2>&1; then
        echo '✅ complieaze_data_ingestion command found'
        echo '📦 Location:' \$(which complieaze_data_ingestion)
        echo '📦 Python:' \$(python --version)
        pip list | grep -i ellm || echo 'No ellm package found'
      else
        echo '❌ complieaze_data_ingestion command not found'
        pip list | grep -i ellm || echo 'No ellm package found'
        exit 1
      fi
    " >> "$CURRENT_LOG_FILE" 2>&1
    VERIFY_STATUS=$?

    if [[ $VERIFY_STATUS -eq 0 ]]; then
        log "✅ Environment verification successful."
    else
        log "❌ Environment verification failed."
        exit 1
    fi
}

# ==============================
# Function 3: Verify Regulator Config Files
# ==============================
verify_regulator_configs() {
    log "📋 Verifying regulator config files..."
    for reg in "${REGULATORS[@]}"; do
        REG_CONFIG_FILE="$CONFIG_DIR/${reg,,}_data_ingestion_config.toml"
        if [[ -f "$REG_CONFIG_FILE" ]]; then
            log "✅ Config found for $reg: $REG_CONFIG_FILE"
        else
            log "⚠️ Warning: Config not found for $reg at $REG_CONFIG_FILE"
        fi
    done
    log "✅ Config file verification completed."
}

# ==============================
# Function 4: Setup Cron Jobs
# ==============================
setup_cron_jobs() {
    log "🛠️ Setting up cron jobs..."

    DATAPIPELINE_CRON_TEMP_DIR="$AZURE_HOME/datapipeline_cron_temp"
    sudo -u "$WEBAPP_USER" mkdir -p "$DATAPIPELINE_CRON_TEMP_DIR"

    CRON_TEMP=$(sudo -u "$WEBAPP_USER" bash -c "mktemp '${DATAPIPELINE_CRON_TEMP_DIR}/${DATAPIPELINE_CRON_TEMP_PATTERN}'")

    sudo -u "$WEBAPP_USER" bash -c "crontab -l 2>/dev/null | grep -v 'complieaze_data_ingestion' > '$CRON_TEMP'" || true

    CRON_START_HOUR=4
    for index in "${!REGULATORS[@]}"; do
        reg="${REGULATORS[$index]}"
        minute=15
        hour=$(( (CRON_START_HOUR + index * 2) % 24 ))
        REG_CONFIG_FILE="$CONFIG_DIR/${reg,,}_data_ingestion_config.toml"
        RUN_SCRIPT="$SCRIPTS_PATH/incremental_data_ingestion.sh"

        CRON_ENTRY="$minute $hour * * * bash $RUN_SCRIPT ${reg,,} $REG_CONFIG_FILE"

        printf "%s\n" "$CRON_ENTRY" | sudo -u "$WEBAPP_USER" tee -a "$CRON_TEMP" > /dev/null
        log "✅ Added cron for $reg: $minute $hour * * *"
        log "   ↳ Uses: $RUN_SCRIPT ${reg,,} $REG_CONFIG_FILE"
    done

    if sudo -u "$WEBAPP_USER" crontab "$CRON_TEMP"; then
        log "✅ Cron jobs installed successfully."
    else
        log "❌ Failed to install cron jobs."
    fi

    rm -f "$CRON_TEMP" 2>/dev/null || true
}


# ==============================
# Function 5: Show Cron Jobs
# ==============================
show_cron_jobs() {
    log "📋 Current cron jobs:"
    if sudo -u "$WEBAPP_USER" crontab -l | grep -q 'incremental_data_ingestion.sh'; then
        sudo -u "$WEBAPP_USER" crontab -l | grep 'incremental_data_ingestion.sh' | tee -a "$CURRENT_LOG_FILE"
    else
        log "No jobs found related to incremental_data_ingestion.sh"
    fi
}

# ==============================
# Main Execution
# ==============================
log "==================== Starting Data Pipeline Cron Setup ===================="

validate_config
verify_virtual_env
verify_regulator_configs
setup_cron_jobs
show_cron_jobs

log "==================== Script Execution Finished ===================="


