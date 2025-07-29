#!/bin/bash

# graph_database.sh
# Downloads CSV and executes the graph database ingestion script
# Usage: ./graph_database.sh [log_file_path]

AZURE_HOME="/home/azureuser"

# Check if log file path is provided as argument
if [ $# -eq 0 ]; then
    # Default log file path
    LOG_FILE="$AZURE_HOME/graph_database_ingestion_log.txt"
    GRAPH_TIME_LOG="$AZURE_HOME/graph_database_time_calculation_log.txt"
    echo "ℹ️  No log file specified. Using default: $LOG_FILE"
elif [ $# -eq 1 ]; then
    # Use provided log file path
    LOG_FILE="$1"
    # Create time log with same base name but different suffix
    LOG_DIR=$(dirname "$LOG_FILE")
    LOG_BASE=$(basename "$LOG_FILE" .txt)
    LOG_BASE=$(basename "$LOG_BASE" .log)
    GRAPH_TIME_LOG="$LOG_DIR/${LOG_BASE}_time_calculation.txt"
    echo "ℹ️  Using custom log file: $LOG_FILE"
    echo "ℹ️  Time log will be saved to: $GRAPH_TIME_LOG"
elif [ $# -eq 2 ]; then
    # Use both provided log file paths
    LOG_FILE="$1"
    GRAPH_TIME_LOG="$2"
    echo "ℹ️  Using custom log file: $LOG_FILE"
    echo "ℹ️  Using custom time log: $GRAPH_TIME_LOG"
else
    echo "❌ Usage: $0 [main_log_file] [time_log_file]"
    echo "   Examples:"
    echo "     $0                                    # Use default logs"
    echo "     $0 /path/to/custom.log               # Custom main log, auto-generated time log"
    echo "     $0 /path/to/main.log /path/to/time.log  # Both custom logs"
    exit 1
fi

# Ensure log directory exists
LOG_DIR=$(dirname "$LOG_FILE")
if [ ! -d "$LOG_DIR" ]; then
    echo "📁 Creating log directory: $LOG_DIR"
    mkdir -p "$LOG_DIR"
fi

TIME_LOG_DIR=$(dirname "$GRAPH_TIME_LOG")
if [ ! -d "$TIME_LOG_DIR" ]; then
    echo "📁 Creating time log directory: $TIME_LOG_DIR"
    mkdir -p "$TIME_LOG_DIR"
fi

CSV_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/all_graphdb_export.csv?sp=r&st=2025-07-20T16:52:09Z&se=2026-04-10T01:07:09Z&spr=https&sv=2024-11-04&sr=b&sig=9Hve94kJ1iWAm2FKvmSmDDenvCAze520cSRdKeKByhE%3D"
CSV_FILE="$AZURE_HOME/all_graphdb_export.csv"

VENV_PATH="$AZURE_HOME/scripts/.venv"
CONFIG_PATH="$AZURE_HOME/config/azure_config.toml"
SECRETS_PATH="$AZURE_HOME/config/.secrets.toml"
SCRIPTS_PATH="$AZURE_HOME/scripts"

echo "==================== Starting Graph DB Ingestion ====================" | tee -a "$LOG_FILE"
START_TIME=$(date +%s)
echo "Start Time: $(date -d @$START_TIME)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Step 1: Download CSV
echo "📥 Downloading all_graphdb_export.csv..." | tee -a "$LOG_FILE"
if aria2c -c -x 16 -s 16 -d "$AZURE_HOME" -o "all_graphdb_export.csv" "$CSV_URL"; then
    echo "✅ CSV downloaded successfully to $CSV_FILE." | tee -a "$LOG_FILE"
else
    echo "❌ Failed to download CSV from blob storage." | tee -a "$LOG_FILE"
    STATUS="CSV Download Failed"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$GRAPH_TIME_LOG"
    exit 1
fi

# Step 2: Verify CSV exists
if [ ! -f "$CSV_FILE" ]; then
    echo "❌ CSV file not found at $CSV_FILE" | tee -a "$LOG_FILE"
    STATUS="CSV Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    {
        echo "End Time   : $(date -d @$END_TIME)"
        echo "Status     : $STATUS"
        echo "Total Time : $TOTAL_TIME seconds"
    } >> "$GRAPH_TIME_LOG"
    exit 1
fi

# Step 3: Verify virtual environment and wheel package installation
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
    } >> "$GRAPH_TIME_LOG"
    exit 1
fi

# Verify that graph_db_ingestion command is available
sudo -u azureuser HOME=$AZURE_HOME bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $SCRIPTS_PATH
  source $VENV_PATH/bin/activate
  
  echo '🔍 Checking if graph_db_ingestion command is available...'
  if command -v graph_db_ingestion >/dev/null 2>&1; then
    echo '✅ graph_db_ingestion command found'
    echo '📦 Command location:' \$(which graph_db_ingestion)
  else
    echo '❌ graph_db_ingestion command not found'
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
    } >> "$GRAPH_TIME_LOG"
    exit 1
fi

# Step 4: Run CLI entrypoint graph_db_ingestion
echo "🚀 Running graph_db_ingestion command..." | tee -a "$LOG_FILE"
INGESTION_START_TIME=$(date +%s)

sudo -u azureuser HOME=$AZURE_HOME bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $SCRIPTS_PATH
  source $VENV_PATH/bin/activate
  
  echo '🐍 Virtual environment activated'
  echo '📍 Current working directory:' \$(pwd)
  echo '🔧 Running graph_db_ingestion with config files...'
  
  graph_db_ingestion -c $CONFIG_PATH -s $SECRETS_PATH
" >> "$LOG_FILE" 2>&1
GRAPH_INGEST_STATUS=$?
INGESTION_END_TIME=$(date +%s)
INGESTION_DURATION=$((INGESTION_END_TIME - INGESTION_START_TIME))

if [ $GRAPH_INGEST_STATUS -eq 0 ]; then
    echo "✅ Graph DB ingestion completed successfully. Time taken: $INGESTION_DURATION seconds." | tee -a "$LOG_FILE"
    STATUS="Success"
else
    echo "❌ Graph DB ingestion failed. Check logs for more info." | tee -a "$LOG_FILE"
    STATUS="Ingestion Failed"
fi

# Step 5: Final summary and time log
END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))

echo "" | tee -a "$LOG_FILE"
echo "End Time: $(date -d @$END_TIME)" | tee -a "$LOG_FILE"
echo "Total Execution Time: $TOTAL_TIME seconds" | tee -a "$LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$LOG_FILE"

# Save time metrics
{
    echo "==================== Graph DB Ingestion Time Summary ===================="
    echo "Start Time : $(date -d @$START_TIME)"
    echo "End Time   : $(date -d @$END_TIME)"
    echo "Status     : $STATUS"
    echo "Total Time : $TOTAL_TIME seconds"
    echo ""
    echo "Phase Breakdown:"
    echo "  Verification: $VERIFY_DURATION seconds"
    echo "  Ingestion   : $INGESTION_DURATION seconds"
} >> "$GRAPH_TIME_LOG"