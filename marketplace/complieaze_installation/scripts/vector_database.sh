#!/bin/bash

# vector_database.sh
# Runs the vector_db_ingestion CLI command using already installed wheel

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

echo "==================== Starting Vector Database Ingestion ====================" | tee -a "$LOG_FILE"
START_TIME=$(date +%s)
echo "Start Time: $(date -d @$START_TIME)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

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
    } >> "$VECTOR_TIME_LOG"
    exit 1
fi

# Verify that vector_db_ingestion command is available
sudo -u azureuser HOME=$AZURE_HOME bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $SCRIPTS_PATH
  source $VENV_PATH/bin/activate
  
  echo '🔍 Checking if vector_db_ingestion command is available...'
  if command -v vector_db_ingestion >/dev/null 2>&1; then
    echo '✅ vector_db_ingestion command found'
    echo '📦 Command location:' \$(which vector_db_ingestion)
  else
    echo '❌ vector_db_ingestion command not found'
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
    } >> "$VECTOR_TIME_LOG"
    exit 1
fi

# Step 2: Run CLI entrypoint vector_db_ingestion
echo "🚀 Running vector_db_ingestion command..." | tee -a "$LOG_FILE"
INGESTION_START_TIME=$(date +%s)

sudo -u azureuser HOME=$AZURE_HOME bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $SCRIPTS_PATH
  source $VENV_PATH/bin/activate
  
  echo '🐍 Virtual environment activated'
  echo '📍 Current working directory:' \$(pwd)
  echo '🔧 Running vector_db_ingestion with config files...'
  
  vector_db_ingestion -c $CONFIG_PATH -s $SECRETS_PATH
" >> "$LOG_FILE" 2>&1
VECTOR_INGEST_STATUS=$?
INGESTION_END_TIME=$(date +%s)
INGESTION_DURATION=$((INGESTION_END_TIME - INGESTION_START_TIME))

if [ $VECTOR_INGEST_STATUS -eq 0 ]; then
    echo "✅ Vector DB ingestion completed successfully. Time taken: $INGESTION_DURATION seconds." | tee -a "$LOG_FILE"
    STATUS="Success"
else
    echo "❌ Vector DB ingestion failed. Check logs for more info." | tee -a "$LOG_FILE"
    STATUS="Ingestion Failed"
fi

# Step 3: Final summary and time log
END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))

echo "" | tee -a "$LOG_FILE"
echo "End Time: $(date -d @$END_TIME)" | tee -a "$LOG_FILE"
echo "Total Execution Time: $TOTAL_TIME seconds" | tee -a "$LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$LOG_FILE"

# Save time metrics with phase breakdown
{
    echo "==================== Vector DB Ingestion Time Summary ===================="
    echo "Start Time : $(date -d @$START_TIME)"
    echo "End Time   : $(date -d @$END_TIME)"
    echo "Status     : $STATUS"
    echo "Total Time : $TOTAL_TIME seconds"
    echo ""
    echo "Phase Breakdown:"
    echo "  Verification: $VERIFY_DURATION seconds"
    echo "  Ingestion   : $INGESTION_DURATION seconds"
} >> "$VECTOR_TIME_LOG"