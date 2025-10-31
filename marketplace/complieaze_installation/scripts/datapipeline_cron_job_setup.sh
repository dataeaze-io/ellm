#!/bin/bash

# datapipeline_cron_job_setup.sh
# Sets up cron jobs per regulator using already installed wheel

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="$SCRIPT_DIR/settings.conf"
if [[ -f "$CONFIG_FILE" ]]; then
    source "$CONFIG_FILE"
    echo "✅ Configuration loaded from: $CONFIG_FILE"
else
    echo "❌ Configuration file not found: $CONFIG_FILE"
    echo "💡 Please ensure settings.conf exists in the same directory as this script."
    exit 1
fi

CURRENT_LOG_FILE="$CRON_LOG_FILE"
CURRENT_TIME_LOG="$CRON_TIME_LOG"

sudo chown "$WEBAPP_USER:$WEBAPP_USER" "$CURRENT_LOG_FILE" "$CURRENT_TIME_LOG" 2>/dev/null || true
sudo touch "$CURRENT_LOG_FILE" "$CURRENT_TIME_LOG"
sudo chown "$WEBAPP_USER:$WEBAPP_USER" "$CURRENT_LOG_FILE" "$CURRENT_TIME_LOG"

echo "==================== Starting Data Pipeline Cron Setup ====================" | tee -a "$CURRENT_LOG_FILE"
START_TIME=$(date +%s)
echo "Start Time: $(date -d @$START_TIME)" | tee -a "$CURRENT_LOG_FILE"
echo "" | tee -a "$CURRENT_LOG_FILE"

echo "📋 Reading regulators from $CONFIG_PATH..." | tee -a "$CURRENT_LOG_FILE"
if [ ! -f "$CONFIG_PATH" ]; then
    echo "❌ Config file not found at $CONFIG_PATH" | tee -a "$CURRENT_LOG_FILE"
    STATUS="Config File Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$CURRENT_TIME_LOG"
    exit 1
fi

RAW_REGULATORS=$(grep "^PUBLIC_REGULATORS" "$CONFIG_PATH" | cut -d '=' -f2- | tr -d '[]" ')
if [ -z "$RAW_REGULATORS" ]; then
    echo "❌ PUBLIC_REGULATORS not found in config file" | tee -a "$CURRENT_LOG_FILE"
    STATUS="Regulators Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$CURRENT_TIME_LOG"
    exit 1
fi

IFS=',' read -r -a REGULATORS <<< "$RAW_REGULATORS"
echo "✅ Found regulators: ${REGULATORS[*]}" | tee -a "$CURRENT_LOG_FILE"

# Step 1: Verify venv and wheel
echo "🔍 Verifying virtual environment and installed packages..." | tee -a "$CURRENT_LOG_FILE"
VERIFY_START_TIME=$(date +%s)

if [ ! -d "$VENV_PATH" ]; then
    echo "❌ Virtual environment not found at $VENV_PATH" | tee -a "$CURRENT_LOG_FILE"
    STATUS="Virtual Environment Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$CURRENT_TIME_LOG"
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
VERIFY_END_TIME=$(date +%s)
VERIFY_DURATION=$((VERIFY_END_TIME - VERIFY_START_TIME))

if [ $VERIFY_STATUS -eq 0 ]; then
    echo "✅ Environment verification successful. Time taken: $VERIFY_DURATION seconds." | tee -a "$CURRENT_LOG_FILE"
else
    echo "❌ Environment verification failed." | tee -a "$CURRENT_LOG_FILE"
    STATUS="Environment Verification Failed"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$CURRENT_TIME_LOG"
    exit 1
fi

# Step 2: Verify per-regulator config files
echo "📋 Verifying regulator config files..." | tee -a "$CURRENT_LOG_FILE"
CONFIG_CHECK_START_TIME=$(date +%s)
for reg in "${REGULATORS[@]}"; do
    REG_CONFIG_FILE="$CONFIG_DIR/${reg,,}_data_ingestion_config.toml"
    if [ ! -f "$REG_CONFIG_FILE" ]; then
        echo "⚠️ Warning: Config not found for $reg at $REG_CONFIG_FILE" | tee -a "$CURRENT_LOG_FILE"
    else
        echo "✅ Config found for $reg: $REG_CONFIG_FILE" | tee -a "$CURRENT_LOG_FILE"
    fi
done
CONFIG_CHECK_END_TIME=$(date +%s)
CONFIG_CHECK_DURATION=$((CONFIG_CHECK_END_TIME - CONFIG_CHECK_START_TIME))
echo "✅ Config file verification completed. Time taken: $CONFIG_CHECK_DURATION seconds." | tee -a "$CURRENT_LOG_FILE"

# Step 3: Setup cron jobs
echo "🛠️ Setting up cron jobs..." | tee -a "$CURRENT_LOG_FILE"
CRON_START_TIME=$(date +%s)


# Step A: Create temp directory in user's home (safe)
DATAPIPELINE_CRON_TEMP_DIR="$AZURE_HOME/datapipeline_cron_temp"
sudo -u "$WEBAPP_USER" mkdir -p "$DATAPIPELINE_CRON_TEMP_DIR"
# Step B: Generate temp file as $WEBAPP_USER
CRON_TEMP=$(sudo -u "$WEBAPP_USER" bash -c "mktemp '${DATAPIPELINE_CRON_TEMP_DIR}/${DATAPIPELINE_CRON_TEMP_PATTERN}'")
# Step C: Export existing cron jobs except data_ingestion
sudo -u "$WEBAPP_USER" bash -c "crontab -l 2>/dev/null | grep -v 'complieaze_data_ingestion' > '$CRON_TEMP'" || true


for index in "${!REGULATORS[@]}"; do
    reg="${REGULATORS[$index]}"
    # hour=$(( (CRON_START_HOUR + index * 2) % 24 ))
    minute=0
    hour=$(( ($CRON_START_HOUR + index * 2) % 24 ))
    REG_CONFIG_FILE="$CONFIG_DIR/${reg,,}_data_ingestion_config.toml"

    CRON_ENTRY="$minute $hour * * * bash -c 'LOG_DIR=\"$AZURE_HOME/logs\"; \
mkdir -p \"\$LOG_DIR\"; \
LOG_FILE=\"\$LOG_DIR/${reg,,}_pipeline_\$(date +\\%Y\\%m\\%d).log\"; \
echo \"==== \$(date) ====\" >> \"\$LOG_FILE\" 2>&1; \
export PATH=$AZURE_HOME/.local/bin:\$PATH; \
cd $SCRIPTS_PATH || exit; \
echo \"PWD: \$(pwd)\" >> \"\$LOG_FILE\" 2>&1; \
echo \"Activating venv...\" >> \"\$LOG_FILE\" 2>&1; \
source $VENV_PATH/bin/activate; \
which python >> \"\$LOG_FILE\" 2>&1; \
echo \"Running ingestion for ${reg,,}...\" >> \"\$LOG_FILE\" 2>&1; \
$VENV_PATH/bin/complieaze_data_ingestion -c $REG_CONFIG_FILE -t pull_and_ingest >> \"\$LOG_FILE\" 2>&1; \
echo \"Completed at \$(date)\" >> \"\$LOG_FILE\" 2>&1'"

    # sudo -u "$WEBAPP_USER" bash -c "echo '$CRON_ENTRY' >> '$CRON_TEMP'"
    printf "%s\n" "$CRON_ENTRY" | sudo -u "$WEBAPP_USER" tee -a "$CRON_TEMP" > /dev/null
    echo "✅ Added cron for $reg: 1 $hour * * *" | tee -a "$CURRENT_LOG_FILE"
done

if sudo -u "$WEBAPP_USER" crontab "$CRON_TEMP"; then
    CRON_END_TIME=$(date +%s)
    CRON_DURATION=$((CRON_END_TIME - CRON_START_TIME))
    echo "✅ Cron jobs installed. Time taken: $CRON_DURATION seconds." | tee -a "$CURRENT_LOG_FILE"
    STATUS="Success"
else
    echo "❌ Failed to install cron jobs" | tee -a "$CURRENT_LOG_FILE"
    STATUS="Cron Installation Failed"
fi

rm -f "$CRON_TEMP" 2>/dev/null || true

echo "📅 Current cron jobs:" | tee -a "$CURRENT_LOG_FILE"
sudo -u "$WEBAPP_USER" crontab -l | grep 'complieaze_data_ingestion' | tee -a "$CURRENT_LOG_FILE" || echo "No jobs found." | tee -a "$CURRENT_LOG_FILE"

# Step 4: Final summary
END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))

echo "" | tee -a "$CURRENT_LOG_FILE"
echo "End Time: $(date -d @$END_TIME)" | tee -a "$CURRENT_LOG_FILE"
echo "Total Execution Time: $TOTAL_TIME seconds" | tee -a "$CURRENT_LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$CURRENT_LOG_FILE"

{
    echo "==================== Data Pipeline Cron Setup Time Summary ===================="
    echo "Start Time      : $(date -d @$START_TIME)"
    echo "End Time        : $(date -d @$END_TIME)"
    echo "Status          : $STATUS"
    echo "Total Time      : $TOTAL_TIME seconds"
    echo ""
    echo "Phase Breakdown:"
    echo "  Verification    : $VERIFY_DURATION seconds"
    echo "  Config Check    : $CONFIG_CHECK_DURATION seconds"
    echo "  Cron Setup      : $CRON_DURATION seconds"
    echo ""
    echo "Configured Regulators: ${REGULATORS[*]}"
    echo "Number of Cron Jobs : ${#REGULATORS[@]}"
    echo "Start Hour Setting  : $CRON_START_HOUR"
} >> "$CURRENT_TIME_LOG"