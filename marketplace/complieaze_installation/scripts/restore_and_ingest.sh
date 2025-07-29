#!/bin/bash

# restore_and_ingest.sh
# Downloads ZIP file, extracts it, and runs text database ingestion

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Source configuration file
CONFIG_FILE="$SCRIPT_DIR/settings.conf"
if [[ -f "$CONFIG_FILE" ]]; then
    source "$CONFIG_FILE"
    echo "✅ Configuration loaded from: $CONFIG_FILE"
else
    echo "❌ Configuration file not found: $CONFIG_FILE"
    echo "💡 Please ensure settings.conf exists in the same directory as this script."
    exit 1
fi

# Use configuration variables
CURRENT_LOG_FILE="$TEXT_LOG_FILE"
CURRENT_TIME_LOG="$TEXT_TIME_LOG"

RESTORE_INGEST_START_TIME=$(date +%s)

# Step 0: Ensure correct permissions
echo "Ensuring necessary directories exist with correct permissions..." | tee -a "$CURRENT_LOG_FILE"
sudo chown -R azureuser:azureuser "$AZURE_HOME/data/" 2>/dev/null || true
sudo chmod -R 755 "$AZURE_HOME/data/" 2>/dev/null || true
sudo chmod -R 755 "$TARGET_DIR"

echo "==================== Starting Database Restore ====================" | tee -a "$CURRENT_LOG_FILE"
echo "Timestamp: $(date)" | tee -a "$CURRENT_LOG_FILE"
echo "" | tee -a "$CURRENT_LOG_FILE"

# Step 1: Download ZIP
echo "📥 Downloading complieaze_data.zip..." | tee -a "$CURRENT_LOG_FILE"
ZIP_DOWNLOAD_START_TIME=$(date +%s)

if aria2c -c -x 16 -s 16 -d "$AZURE_HOME" -o "complieaze_data.zip" "$ZIP_URL"; then
    ZIP_DOWNLOAD_END_TIME=$(date +%s)
    ZIP_DOWNLOAD_DURATION=$((ZIP_DOWNLOAD_END_TIME - ZIP_DOWNLOAD_START_TIME))
    echo "✅ ZIP download successful. Time taken: $ZIP_DOWNLOAD_DURATION seconds." | tee -a "$CURRENT_LOG_FILE"
else
    echo "❌ ZIP download failed." | tee -a "$CURRENT_LOG_FILE"
    STATUS="ZIP Download Failed"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - RESTORE_INGEST_START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$CURRENT_TIME_LOG"
    exit 1
fi

# Step 2: Validate ZIP exists
if [ ! -f "$ZIP_FILE" ]; then
    echo "❌ ZIP file not found at $ZIP_FILE" | tee -a "$CURRENT_LOG_FILE"
    STATUS="ZIP File Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - RESTORE_INGEST_START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$CURRENT_TIME_LOG"
    exit 1
fi

# Step 3: Unzip
echo "📦 Unzipping to $TARGET_DIR..." | tee -a "$CURRENT_LOG_FILE"
UNZIP_START_TIME=$(date +%s)

if unzip -o "$ZIP_FILE" -d "$TARGET_DIR" >> "$CURRENT_LOG_FILE" 2>&1; then
    UNZIP_END_TIME=$(date +%s)
    UNZIP_DURATION=$((UNZIP_END_TIME - UNZIP_START_TIME))
    echo "✅ Unzip successful. Time taken: $UNZIP_DURATION seconds." | tee -a "$CURRENT_LOG_FILE"
    rm -f "$ZIP_FILE"
    echo "🔧 Fixing permissions..." | tee -a "$CURRENT_LOG_FILE"
    sudo chown -R azureuser:azureuser "$TARGET_DIR"
    sudo chmod -R 755 "$TARGET_DIR"
else
    echo "❌ Unzip failed. Exiting." | tee -a "$CURRENT_LOG_FILE"
    STATUS="Unzip Failed"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - RESTORE_INGEST_START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$CURRENT_TIME_LOG"
    exit 1
fi

# Step 4: Verify virtual environment and wheel package installation
echo "🔍 Verifying virtual environment and installed packages..." | tee -a "$CURRENT_LOG_FILE"
VERIFY_START_TIME=$(date +%s)

# Check if virtual environment exists
if [ ! -d "$VENV_PATH" ]; then
    echo "❌ Virtual environment not found at $VENV_PATH" | tee -a "$CURRENT_LOG_FILE"
    echo "💡 Please run the UV installation script first to create the environment and install dependencies." | tee -a "$CURRENT_LOG_FILE"
    STATUS="Virtual Environment Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - RESTORE_INGEST_START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$CURRENT_TIME_LOG"
    exit 1
fi

# Verify that text_db_ingestion command is available
sudo -u azureuser HOME=$AZURE_HOME bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $SCRIPTS_PATH
  source $VENV_PATH/bin/activate
  
  echo '🔍 Checking if text_db_ingestion command is available...'
  if command -v text_db_ingestion >/dev/null 2>&1; then
    echo '✅ text_db_ingestion command found'
    echo '📦 Command location:' \$(which text_db_ingestion)
  else
    echo '❌ text_db_ingestion command not found'
    echo '💡 Available commands:'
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
    echo "❌ Environment verification failed. The wheel package may not be installed properly." | tee -a "$CURRENT_LOG_FILE"
    echo "💡 Please run the UV installation script first to install the wheel package." | tee -a "$CURRENT_LOG_FILE"
    STATUS="Environment Verification Failed"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - RESTORE_INGEST_START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$CURRENT_TIME_LOG"
    exit 1
fi

# Step 5: Run text_db_ingestion
echo "🚀 Running text_db_ingestion command..." | tee -a "$CURRENT_LOG_FILE"
INGESTION_START_TIME=$(date +%s)

sudo -u azureuser HOME=$AZURE_HOME bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $SCRIPTS_PATH
  source $VENV_PATH/bin/activate
  export PATH=\"/usr/lib/postgresql/$PG_VERSION/bin:\$PATH\"
  
  echo '🐍 Virtual environment activated'
  echo '📍 Current working directory:' \$(pwd)
  echo '🔧 PostgreSQL version:' \$(psql --version 2>/dev/null || echo 'PostgreSQL client not found')
  echo '🔧 Running text_db_ingestion with config files...'
  
  text_db_ingestion -c $CONFIG_PATH -s $SECRETS_PATH
" >> "$CURRENT_LOG_FILE" 2>&1
TEXT_INGEST_STATUS=$?
INGESTION_END_TIME=$(date +%s)
INGESTION_DURATION=$((INGESTION_END_TIME - INGESTION_START_TIME))

if [ $TEXT_INGEST_STATUS -eq 0 ]; then
    echo "✅ Text DB ingestion completed successfully. Time taken: $INGESTION_DURATION seconds." | tee -a "$CURRENT_LOG_FILE"
    STATUS="Success"
else
    echo "❌ Text DB ingestion failed. Check logs for more info." | tee -a "$CURRENT_LOG_FILE"
    STATUS="Ingestion Failed"
fi

# Step 6: Summary
RESTORE_INGEST_END_TIME=$(date +%s)
TOTAL_DURATION=$((RESTORE_INGEST_END_TIME - RESTORE_INGEST_START_TIME))

echo "" | tee -a "$CURRENT_LOG_FILE"
echo "End Time: $(date -d @$RESTORE_INGEST_END_TIME)" | tee -a "$CURRENT_LOG_FILE"
echo "Total Execution Time: $TOTAL_DURATION seconds" | tee -a "$CURRENT_LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$CURRENT_LOG_FILE"

# Save detailed time metrics
{
    echo "==================== Text DB Restore & Ingest Time Summary ===================="
    echo "Start Time : $(date -d @$RESTORE_INGEST_START_TIME)"
    echo "End Time   : $(date -d @$RESTORE_INGEST_END_TIME)"
    echo "Status     : $STATUS"
    echo "Total Time : $TOTAL_DURATION seconds"
    echo ""
    echo "Phase Breakdown:"
    echo "  ZIP Download  : $ZIP_DOWNLOAD_DURATION seconds"
    echo "  Unzipping     : $UNZIP_DURATION seconds"
    echo "  Verification  : $VERIFY_DURATION seconds"
    echo "  Ingestion     : $INGESTION_DURATION seconds"
} >> "$CURRENT_TIME_LOG"