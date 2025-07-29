#!/bin/bash

# vector_database.sh
# Installs the wheel and runs the vector_db_ingestion CLI command

# ==============================
# Configurable Paths
# ==============================
AZURE_HOME="/home/azureuser"
LOG_FILE="$AZURE_HOME/vector_database_migration_log.txt"
VECTOR_TIME_LOG="$AZURE_HOME/vector_database_time_calculation_log.txt"
VENV_PATH="$AZURE_HOME/scripts/.venv"
DIST_DIR="$AZURE_HOME/scripts/dist"
CONFIG_PATH="$AZURE_HOME/config/azure_config.toml"
SECRETS_PATH="$AZURE_HOME/config/.secrets.toml"

echo "==================== Starting Vector Database Ingestion ====================" | tee -a "$LOG_FILE"
START_TIME=$(date +%s)
echo "Start Time: $(date -d @$START_TIME)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Step 1: Install .whl using uv pip
echo "📦 Installing .whl package..." | tee -a "$LOG_FILE"
INSTALL_START_TIME=$(date +%s)

sudo -u azureuser HOME=$AZURE_HOME bash -c "
  cd $AZURE_HOME
  source $VENV_PATH/bin/activate
  uv pip install $DIST_DIR/*.whl
" >> "$LOG_FILE" 2>&1
INSTALL_STATUS=$?
INSTALL_END_TIME=$(date +%s)
INSTALL_DURATION=$((INSTALL_END_TIME - INSTALL_START_TIME))

if [ $INSTALL_STATUS -eq 0 ]; then
    echo "✅ .whl package installation successful. Time taken: $INSTALL_DURATION seconds." | tee -a "$LOG_FILE"
else
    echo "❌ .whl package installation failed. See log." | tee -a "$LOG_FILE"
    STATUS="Wheel Installation Failed"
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
  cd $AZURE_HOME
  source $VENV_PATH/bin/activate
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

END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))

echo "" | tee -a "$LOG_FILE"
echo "End Time: $(date -d @$END_TIME)" | tee -a "$LOG_FILE"
echo "Total Execution Time: $TOTAL_TIME seconds" | tee -a "$LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$LOG_FILE"

# Write to separate time log
echo "==================== Vector DB Ingestion Time Summary ====================" >> "$VECTOR_TIME_LOG"
echo "Start Time : $(date -d @$START_TIME)" >> "$VECTOR_TIME_LOG"
echo "End Time   : $(date -d @$END_TIME)" >> "$VECTOR_TIME_LOG"
echo "Status     : $STATUS" >> "$VECTOR_TIME_LOG"
echo "Total Time : $TOTAL_TIME seconds" >> "$VECTOR_TIME_LOG"
