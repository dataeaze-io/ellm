#!/bin/bash

# datapipeline_cron_job_setup.sh
# Installs the wheel and sets up cron jobs per regulator

# Set AZURE_HOME, allow override via environment
AZURE_HOME="/home/azureuser" 

LOG_FILE="$AZURE_HOME/data_pipeline_cron_log.txt"
TIME_LOG="$AZURE_HOME/data_pipeline_cron_time_log.txt"
VENV_PATH="$AZURE_HOME/scripts/.venv"
DIST_DIR="$AZURE_HOME/scripts/dist"
CONFIG_PATH="$AZURE_HOME/config/azure_config.toml"
SECRETS_PATH="$AZURE_HOME/config/.secrets.toml"
CONFIG_DIR="$AZURE_HOME/config"

# Fix: Ensure log files have correct ownership
sudo chown azureuser:azureuser "$LOG_FILE" "$TIME_LOG" 2>/dev/null || true
sudo touch "$LOG_FILE" "$TIME_LOG"
sudo chown azureuser:azureuser "$LOG_FILE" "$TIME_LOG"

echo "==================== Starting Data Pipeline Ingestion ====================" | tee -a "$LOG_FILE"
START_TIME=$(date +%s)
echo "Start Time: $(date -d @$START_TIME)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Step 0: Read PUBLIC_REGULATORS from config
echo "📋 Reading regulators from $CONFIG_PATH..." | tee -a "$LOG_FILE"
RAW_REGULATORS=$(grep "^PUBLIC_REGULATORS" "$CONFIG_PATH" | cut -d '=' -f2- | tr -d '[]" ')
IFS=',' read -r -a REGULATORS <<< "$RAW_REGULATORS"
echo "✅ Found regulators: ${REGULATORS[*]}" | tee -a "$LOG_FILE"

# Step 1: Install .whl using uv pip (with improved error handling)
echo "📦 Installing .whl package..." | tee -a "$LOG_FILE"
INSTALL_START_TIME=$(date +%s)

# Check if dist directory exists and contains .whl files
if [ ! -d "$DIST_DIR" ]; then
    echo "❌ Distribution directory $DIST_DIR does not exist." | tee -a "$LOG_FILE"
    STATUS="Directory Missing"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$TIME_LOG"
    exit 1
fi

WHL_COUNT=$(find "$DIST_DIR" -name "*.whl" | wc -l)
if [ "$WHL_COUNT" -eq 0 ]; then
    echo "❌ No .whl files found in $DIST_DIR" | tee -a "$LOG_FILE"
    echo "Contents of $DIST_DIR:" | tee -a "$LOG_FILE"
    ls -la "$DIST_DIR" | tee -a "$LOG_FILE"
    STATUS="No Wheel Files"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$TIME_LOG"
    exit 1
fi

echo "Found $WHL_COUNT .whl file(s) in $DIST_DIR" | tee -a "$LOG_FILE"

# Check if virtual environment exists
if [ ! -f "$VENV_PATH/bin/activate" ]; then
    echo "❌ Virtual environment not found at $VENV_PATH" | tee -a "$LOG_FILE"
    STATUS="Virtual Environment Missing"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$TIME_LOG"
    exit 1
fi

# Create a temporary log file for the installation process
TEMP_LOG=$(mktemp)
sudo chown azureuser:azureuser "$TEMP_LOG"

sudo -u azureuser HOME="$AZURE_HOME" bash -c "
  set -e
  export PATH=\$HOME/.local/bin:\$PATH
  cd \"$AZURE_HOME\"
  
  echo \"Activating virtual environment...\" >> \"$TEMP_LOG\"
  source \"$VENV_PATH/bin/activate\"

  echo \"Python version: \$(python --version)\" >> \"$TEMP_LOG\"
  echo \"Pip version: \$(pip --version)\" >> \"$TEMP_LOG\"
  echo \"PATH: \$PATH\" >> \"$TEMP_LOG\"

  # Check if uv is available
  if command -v uv &> /dev/null; then
    echo \"UV version: \$(uv --version)\" >> \"$TEMP_LOG\"
    echo \"UV location: \$(which uv)\" >> \"$TEMP_LOG\"
  else
    echo \"❌ uv command not found in PATH\" >> \"$TEMP_LOG\"
    echo \"Available commands in ~/.local/bin:\" >> \"$TEMP_LOG\"
    ls -la \$HOME/.local/bin/ >> \"$TEMP_LOG\" 2>&1 || echo \"~/.local/bin does not exist\" >> \"$TEMP_LOG\"
    exit 1
  fi

  echo \"Installing wheel files from $DIST_DIR...\" >> \"$TEMP_LOG\"

  for whl_file in \"$DIST_DIR\"/*.whl; do
    echo \"Installing: \$whl_file\" >> \"$TEMP_LOG\"
    uv pip install --break-system-packages \"\$whl_file\" >> \"$TEMP_LOG\" 2>&1
  done
  
  echo \"Installation completed successfully\" >> \"$TEMP_LOG\"
"
INSTALL_STATUS=$?

# Copy temp log to main log file
cat "$TEMP_LOG" >> "$LOG_FILE"
rm "$TEMP_LOG"

INSTALL_END_TIME=$(date +%s)
INSTALL_DURATION=$((INSTALL_END_TIME - INSTALL_START_TIME))

if [ $INSTALL_STATUS -eq 0 ]; then
    echo "✅ .whl package installation successful. Time taken: $INSTALL_DURATION seconds." | tee -a "$LOG_FILE"
    STATUS="Install Success"
else
    echo "❌ .whl package installation failed. Time taken: $INSTALL_DURATION seconds. Check log for details." | tee -a "$LOG_FILE"
    STATUS="Wheel Installation Failed"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$TIME_LOG"
    exit 1
fi

# Step 3: Set up cron jobs for each regulator
echo "🛠️ Adding cron jobs for each regulator..." | tee -a "$LOG_FILE"
START_HOUR=1

# Create a temporary file in azureuser's home directory to avoid permission issues
CRON_TEMP="$AZURE_HOME/temp_crontab_$"

# Get existing cron jobs (excluding our data ingestion jobs) and save to temp file
sudo -u azureuser bash -c "crontab -l 2>/dev/null | grep -v 'complieaze_data_ingestion' > '$CRON_TEMP'" || sudo -u azureuser touch "$CRON_TEMP"

# Add new cron jobs for each regulator
for index in "${!REGULATORS[@]}"; do
    reg="${REGULATORS[$index]}"
    hour=$(( (START_HOUR + index * 2) % 24 ))
    CONFIG_FILE="$CONFIG_DIR/${reg,,}_data_ingestion_config.toml"
    
    # Create the cron job entry with proper escaping
    CRON_ENTRY="0 $hour * * * export PATH=/home/azureuser/.local/bin:\$PATH && cd /home/azureuser && /home/azureuser/scripts/.venv/bin/complieaze_data_ingestion -c $CONFIG_FILE -t pull_and_ingest"
    
    # Append to temp file as azureuser
    sudo -u azureuser bash -c "echo '$CRON_ENTRY' >> '$CRON_TEMP'"
    echo "Added cron job for $reg: runs at $hour:00 daily" | tee -a "$LOG_FILE"
done

# Install the new crontab
sudo -u azureuser crontab "$CRON_TEMP"

# Clean up
sudo rm -f "$CRON_TEMP"

echo "✅ Cron jobs successfully configured." | tee -a "$LOG_FILE"

# Optional: Display the installed cron jobs for verification
echo "📅 Current cron jobs:" | tee -a "$LOG_FILE"
sudo -u azureuser crontab -l | tee -a "$LOG_FILE"

# Step 4: Final time log
END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))

echo "" | tee -a "$LOG_FILE"
echo "End Time: $(date -d @$END_TIME)" | tee -a "$LOG_FILE"
echo "Total Execution Time: $TOTAL_TIME seconds" | tee -a "$LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$LOG_FILE"

{
    echo "==================== Data Pipeline Ingestion Time Summary ===================="
    echo "Start Time : $(date -d @$START_TIME)"
    echo "End Time   : $(date -d @$END_TIME)"
    echo "Status     : $STATUS"
    echo "Total Time : $TOTAL_TIME seconds"
} >> "$TIME_LOG"