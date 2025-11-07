#!/bin/bash
set -euo pipefail

# ==========================================================
# Script Name : setup_run_all_incrementals_cron.sh
# Description : Adds a daily cron job to run all incrementals at CRON_START_HOUR as WEBAPP_USER
# ==========================================================

# ==============================
# Global Configuration
# ==============================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTINGS_FILE="${SCRIPT_DIR}/settings.conf"

if [[ ! -f "$SETTINGS_FILE" ]]; then
    echo "❌ Error: Configuration file '$SETTINGS_FILE' not found!" >&2
    exit 1
fi

# shellcheck source=/dev/null
source "$SETTINGS_FILE"

LOG_FILE="${DATAPIPELINE_CRON_SETUP_LOG_FILE:-${AZURE_HOME}/logs/setup_run_all_incrementals_cron.log}"

# ==============================
# Functions
# ==============================

log() {
    echo "$1" | tee -a "$LOG_FILE"
}

validate_config() {
    if [[ -z "${WEBAPP_USER:-}" || -z "${SCRIPTS_PATH:-}" || -z "${CRON_START_HOUR:-}" ]]; then
        log "❌ Error: One or more required variables (WEBAPP_USER, SCRIPTS_PATH, CRON_START_HOUR) are missing in settings.conf"
        exit 1
    fi
}

prepare_paths() {
    RUN_ALL_SCRIPT="${SCRIPTS_PATH}/run_all_incrementals.sh"
    LOG_DIR="${AZURE_HOME}/logs"
    CRON_LOG_FILE="${DATAPIPELINE_CRON_LOG_FILE:-${LOG_DIR}/data_pipeline_cron_log.txt}"
    CRON_JOB="0 ${CRON_START_HOUR} * * * bash ${RUN_ALL_SCRIPT} >> ${CRON_LOG_FILE} 2>&1"

    if [[ ! -f "$RUN_ALL_SCRIPT" ]]; then
        log "❌ Error: Target script '$RUN_ALL_SCRIPT' not found."
        exit 1
    fi
}

create_log_dir() {
    log "📂 Ensuring log directory exists: $LOG_DIR"
    sudo -u "$WEBAPP_USER" mkdir -p "$LOG_DIR"
}

check_existing_cron() {
    log "🔍 Checking if cron job already exists for $WEBAPP_USER..."
    if sudo -u "$WEBAPP_USER" bash -c "crontab -l 2>/dev/null | grep -F '$RUN_ALL_SCRIPT' >/dev/null"; then
        log "✅ Cron job already exists for $WEBAPP_USER. No changes made."
        return 0
    else
        return 1
    fi
}

add_cron_job() {
    log "🆕 Adding cron job for $WEBAPP_USER..."
    sudo -u "$WEBAPP_USER" bash -c "(crontab -l 2>/dev/null; echo '$CRON_JOB') | crontab -"
    log "✅ Cron job added successfully for $WEBAPP_USER!"
}

display_current_crons() {
    log ""
    log "📅 Current cron jobs for $WEBAPP_USER:"
    log "----------------------------------------------------------"
    sudo -u "$WEBAPP_USER" crontab -l | tee -a "$LOG_FILE"
    log "----------------------------------------------------------"
}

# ==============================
# Main Execution Flow
# ==============================

log "=========================================================="
log "🕒 Starting setup for run_all_incrementals cron job"
log "=========================================================="

validate_config
prepare_paths
create_log_dir

if ! check_existing_cron; then
    add_cron_job
fi

display_current_crons

log "✅ Script execution completed successfully."
log "=========================================================="

