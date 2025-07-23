#!/bin/bash

# vector_database.sh
# Executes the vector database migration script

# Log file for detailed script execution
LOG_FILE="/home/azureuser/vector_database_migration_log.txt"

# Log file to store script execution time
VECTOR_TIME_LOG="/home/azureuser/vector_database_time_calculation_log.txt"

# Virtual environment path
VENV_PATH="/home/azureuser/.venv"

# Path to the Python script
SCRIPT_PATH="/home/azureuser/scripts/vector_database_migration.py"

echo "==================== Starting Vector Database Migration ====================" | tee -a "$LOG_FILE"
START_TIME=$(date +%s)
echo "Start Time: $(date -d @$START_TIME)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Step 1: Check if script exists
if [ ! -f "$SCRIPT_PATH" ]; then
    echo "❌ Migration script not found at $SCRIPT_PATH" | tee -a "$LOG_FILE"
    exit 1
fi

# Step 2: Run the Python script using virtualenv
echo "🚀 Executing vector database migration script..." | tee -a "$LOG_FILE"
sudo -u azureuser bash -c "
    source $VENV_PATH/bin/activate
    python $SCRIPT_PATH
" >> "$LOG_FILE" 2>&1

# Step 3: Log success/failure
if [ $? -eq 0 ]; then
    echo "✅ Vector database migration completed successfully." | tee -a "$LOG_FILE"
    STATUS="Success"
else
    echo "❌ Vector database migration failed. Check logs for more info." | tee -a "$LOG_FILE"
    STATUS="Failed"
fi

END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))

echo "" | tee -a "$LOG_FILE"
echo "End Time: $(date -d @$END_TIME)" | tee -a "$LOG_FILE"
echo "Total Execution Time: $TOTAL_TIME seconds" | tee -a "$LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$LOG_FILE"

# Write to separate time log
echo "==================== Vector DB Migration Time Summary ====================" >> "$VECTOR_TIME_LOG"
echo "Start Time : $(date -d @$START_TIME)" >> "$VECTOR_TIME_LOG"
echo "End Time   : $(date -d @$END_TIME)" >> "$VECTOR_TIME_LOG"
echo "Status     : $STATUS" >> "$VECTOR_TIME_LOG"
echo "Total Time : $TOTAL_TIME seconds" >> "$VECTOR_TIME_LOG"
