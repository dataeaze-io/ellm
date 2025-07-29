#!/bin/bash

# datapipeline_cron_job_setup.sh
# Sets up cron jobs per regulator using already installed wheel

# Set AZURE_HOME, allow override via environment
AZURE_HOME="/home/azureuser" 

LOG_FILE="$AZURE_HOME/data_pipeline_cron_log.txt"
TIME_LOG="$AZURE_HOME/data_pipeline_cron_time_log.txt"
VENV_PATH="$AZURE_HOME/scripts/.venv"
SCRIPTS_PATH="$AZURE_HOME/scripts"
CONFIG_PATH="$AZURE_HOME/config/azure_config.toml"
SECRETS_PATH="$AZURE_HOME/config/.secrets.toml"
CONFIG_DIR="$AZURE_HOME/config"

# Fix: Ensure log files have correct ownership
sudo chown azureuser:azureuser "$LOG_FILE" "$TIME_LOG" 2>/dev/null || true
sudo touch "$LOG_FILE" "$TIME_LOG"
sudo chown azureuser:azureuser "$LOG_FILE" "$TIME_LOG"

echo "==================== Starting Data Pipeline Cron Setup ====================" | tee -a "$LOG_FILE"
START_TIME=$(date +%s)
echo "Start Time: $(date -d @$START_TIME)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Step 0: Read PUBLIC_REGULATORS from config
echo "📋 Reading regulators from $CONFIG_PATH..." | tee -a "$LOG_FILE"
if [ ! -f "$CONFIG_PATH" ]; then
    echo "❌ Config file not found at $CONFIG_PATH" | tee -a "$LOG_FILE"
    STATUS="Config File Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$TIME_LOG"
    exit 1
fi

RAW_REGULATORS=$(grep "^PUBLIC_REGULATORS" "$CONFIG_PATH" | cut -d '=' -f2- | tr -d '[]" ')
if [ -z "$RAW_REGULATORS" ]; then
    echo "❌ PUBLIC_REGULATORS not found in config file" | tee -a "$LOG_FILE"
    STATUS="Regulators Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$TIME_LOG"
    exit 1
fi

IFS=',' read -r -a REGULATORS <<< "$RAW_REGULATORS"
echo "✅ Found regulators: ${REGULATORS[*]}" | tee -a "$LOG_FILE"

# Step 1: Verify virtual environment and wheel package installation
echo "🔍 Verifying virtual environment and installed packages..." | tee -a "$LOG_FILE"
VERIFY_START_TIME=$(date +%s)

# Check if virtual environment exists
if [ ! -d "$VENV_PATH" ]; then
    echo "❌ Virtual environment not found at $VENV_PATH" | tee -a "$LOG_FILE"
    echo "💡 Please run the UV installation script first to create the environment and install dependencies." | tee -a "$LOG_FILE"
    STATUS="Virtual Environment Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$TIME_LOG"
    exit 1
fi

# Verify that complieaze_data_ingestion command is available
sudo -u azureuser HOME=$AZURE_HOME bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $SCRIPTS_PATH
  source $VENV_PATH/bin/activate
  
  echo '🔍 Checking if complieaze_data_ingestion command is available...'
  if command -v complieaze_data_ingestion >/dev/null 2>&1; then
    echo '✅ complieaze_data_ingestion command found'
    echo '📦 Command location:' \$(which complieaze_data_ingestion)
    echo '📦 Python version:' \$(python --version)
    echo '📦 Installed packages:'
    pip list | grep -i ellm || echo 'No ellm package found'
  else
    echo '❌ complieaze_data_ingestion command not found'
    echo '💡 Available commands:'
    pip list | grep -i ellm || echo 'No ellm package found'
    exit 1
  fi
" >> "$LOG_FILE" 2>&1
VERIFY_STATUS=$?
VERIFY_END_TIME=$(date +%s)
VERIFY_DURATION=$((VERIFY_END_TIME - VERIFY_START_TIME))

if [ $VERIFY_STATUS -eq 0 ]; then
    echo "✅ Environment verification successful. Time taken: $VERIFY_DURATION seconds." | tee -a "$LOG_FILE"
else
    echo "❌ Environment verification failed. The wheel package may not be installed properly." | tee -a "$LOG_FILE"
    echo "💡 Please run the UV installation script first to install the wheel package." | tee -a "$LOG_FILE"
    STATUS="Environment Verification Failed"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$TIME_LOG"
    exit 1
fi

# Step 2: Verify config files exist for each regulator
echo "📋 Verifying regulator config files..." | tee -a "$LOG_FILE"
CONFIG_CHECK_START_TIME=$(date +%s)

for reg in "${REGULATORS[@]}"; do
    CONFIG_FILE="$CONFIG_DIR/${reg,,}_data_ingestion_config.toml"
    if [ ! -f "$CONFIG_FILE" ]; then
        echo "⚠️ Warning: Config file not found for $reg at $CONFIG_FILE" | tee -a "$LOG_FILE"
    else
        echo "✅ Config file found for $reg: $CONFIG_FILE" | tee -a "$LOG_FILE"
    fi
done

CONFIG_CHECK_END_TIME=$(date +%s)
CONFIG_CHECK_DURATION=$((CONFIG_CHECK_END_TIME - CONFIG_CHECK_START_TIME))
echo "✅ Config file verification completed. Time taken: $CONFIG_CHECK_DURATION seconds." | tee -a "$LOG_FILE"

# Step 3: Set up cron jobs for each regulator
echo "🛠️ Adding cron jobs for each regulator..." | tee -a "$LOG_FILE"
CRON_START_TIME=$(date +%s)
START_HOUR=1

# Create a temporary file in azureuser's home directory to avoid permission issues
CRON_TEMP="$AZURE_HOME/temp_crontab_$$"

# Get existing cron jobs (excluding our data ingestion jobs) and save to temp file
sudo -u azureuser bash -c "crontab -l 2>/dev/null | grep -v 'complieaze_data_ingestion' > '$CRON_TEMP'" || sudo -u azureuser touch "$CRON_TEMP"

# Add new cron jobs for each regulator
for index in "${!REGULATORS[@]}"; do
    reg="${REGULATORS[$index]}"
    hour=$(( (START_HOUR + index * 2) % 24 ))
    CONFIG_FILE="$CONFIG_DIR/${reg,,}_data_ingestion_config.toml"
    
    # Create the cron job entry with proper escaping and environment setup
    CRON_ENTRY="0 $hour * * * export PATH=/home/azureuser/.local/bin:\$PATH && cd /home/azureuser/scripts && source /home/azureuser/scripts/.venv/bin/activate && complieaze_data_ingestion -c $CONFIG_FILE -t pull_and_ingest"
    
    # Append to temp file as azureuser
    sudo -u azureuser bash -c "echo '$CRON_ENTRY' >> '$CRON_TEMP'"
    echo "✅ Added cron job for $reg: runs at $hour:00 daily" | tee -a "$LOG_FILE"
done

# Install the new crontab
if sudo -u azureuser crontab "$CRON_TEMP"; then
    CRON_END_TIME=$(date +%s)
    CRON_DURATION=$((CRON_END_TIME - CRON_START_TIME))
    echo "✅ Cron jobs successfully configured. Time taken: $CRON_DURATION seconds." | tee -a "$LOG_FILE"
    STATUS="Success"
else
    echo "❌ Failed to install cron jobs" | tee -a "$LOG_FILE"
    STATUS="Cron Installation Failed"
fi

# Clean up
sudo rm -f "$CRON_TEMP"

# Display the installed cron jobs for verification
echo "📅 Current cron jobs for data ingestion:" | tee -a "$LOG_FILE"
sudo -u azureuser crontab -l | grep 'complieaze_data_ingestion' | tee -a "$LOG_FILE" || echo "No data ingestion cron jobs found" | tee -a "$LOG_FILE"

# Step 4: Final summary and time log
END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))

echo "" | tee -a "$LOG_FILE"
echo "End Time: $(date -d @$END_TIME)" | tee -a "$LOG_FILE"
echo "Total Execution Time: $TOTAL_TIME seconds" | tee -a "$LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$LOG_FILE"

# Save detailed time metrics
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
} >> "$TIME_LOG"