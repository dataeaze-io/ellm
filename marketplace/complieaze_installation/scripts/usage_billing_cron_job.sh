#!/bin/bash
set -euo pipefail

# Load external config
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${SCRIPT_DIR}/settings.conf"

if [[ -f "$CONFIG_FILE" ]]; then
    source "$CONFIG_FILE"
    echo "✅ Loaded settings from $CONFIG_FILE"
else
    echo "❌ settings.conf not found in $SCRIPT_DIR"
    exit 1
fi

# Script: usage_billing_cron_job.sh
# Description: Sets up a cron job for Azure Usage Billing using CLI entry point from installed wheel (managed_app_usage_billing)

USERNAME="$WEBAPP_USER"
LOG_FILE="$USAGE_LOG_FILE"
TIME_LOG="$USAGE_TIME_LOG"
CRON_LOG_FILE="$USAGE_CRON_LOG"


# Initialize logs
sudo touch "$LOG_FILE" "$TIME_LOG"
sudo chown "$USERNAME:$USERNAME" "$LOG_FILE" "$TIME_LOG"
echo "==================== Starting Azure Usage Billing Cron Setup ====================" | tee -a "$LOG_FILE"
START_TIME=$(date +%s)
echo "Start Time: $(date -d @$START_TIME)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Step 1: Verify environment and CLI
echo "🔍 Verifying CLI environment..." | tee -a "$LOG_FILE"

if [ ! -d "$VENV_PATH" ]; then
    echo "❌ Virtual environment not found at $VENV_PATH" | tee -a "$LOG_FILE"
    echo "💡 Run uv installation script first." | tee -a "$LOG_FILE"
    STATUS="Virtual Environment Missing"
    END_TIME=$(date +%s)
    echo "End Time: $(date -d @$END_TIME)" | tee -a "$LOG_FILE"
    echo "Status: $STATUS" >> "$TIME_LOG"
    exit 1
fi

# Check that CLI is available
CHECK_CLI=$(sudo -u "$USERNAME" HOME="$AZURE_HOME" bash -c "source $VENV_PATH/bin/activate && command -v managed_app_usage_billing || true")

if [ -z "$CHECK_CLI" ]; then
    echo "❌ CLI command 'managed_app_usage_billing' not found in venv" | tee -a "$LOG_FILE"
    echo "💡 Ensure the ellm wheel is installed via uv in this environment." | tee -a "$LOG_FILE"
    STATUS="CLI Missing"
    END_TIME=$(date +%s)
    echo "End Time: $(date -d @$END_TIME)" | tee -a "$LOG_FILE"
    echo "Status: $STATUS" >> "$TIME_LOG"
    exit 1
else
    echo "✅ Found CLI: managed_app_usage_billing at $CHECK_CLI" | tee -a "$LOG_FILE"
fi

# Step 2: Prepare cron entry (hourly execution)
echo "🛠️ Preparing cron job..." | tee -a "$LOG_FILE"
CRON_ENTRY="0 * * * * export PATH=\$HOME/.local/bin:\$PATH && cd $SCRIPTS_PATH && source $VENV_PATH/bin/activate && managed_app_usage_billing >> $CRON_LOG_FILE 2>&1"

# Step 3: Install cron job safely
CRON_TEMP="$AZURE_HOME/temp_usage_crontab_$$"
echo "📋 Writing cron job to temporary file: $CRON_TEMP" | tee -a "$LOG_FILE"

# Preserve other cron jobs
sudo -u "$USERNAME" bash -c "crontab -l 2>/dev/null | grep -v 'managed_app_usage_billing' > '$CRON_TEMP'" || sudo -u "$USERNAME" touch "$CRON_TEMP"
sudo -u "$USERNAME" bash -c "echo '$CRON_ENTRY' >> '$CRON_TEMP'"

if sudo -u "$USERNAME" crontab "$CRON_TEMP"; then
    echo "✅ Cron job installed successfully" | tee -a "$LOG_FILE"
    STATUS="Success"
else
    echo "❌ Failed to install cron job" | tee -a "$LOG_FILE"
    STATUS="Cron Installation Failed"
fi

# Clean up
rm -f "$CRON_TEMP"

# Show installed cron jobs
echo "📅 Current cron jobs for usage billing:" | tee -a "$LOG_FILE"
sudo -u "$USERNAME" crontab -l | grep 'managed_app_usage_billing' | tee -a "$LOG_FILE" || echo "No usage billing cron job found." | tee -a "$LOG_FILE"

# Final summary
END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))
{
    echo ""
    echo "==================== Azure Usage Billing Cron Setup Summary ===================="
    echo "Start Time : $(date -d @$START_TIME)"
    echo "End Time   : $(date -d @$END_TIME)"
    echo "Status     : $STATUS"
    echo "Total Time : $TOTAL_TIME seconds"
} >> "$TIME_LOG"

echo "" | tee -a "$LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$LOG_FILE"

