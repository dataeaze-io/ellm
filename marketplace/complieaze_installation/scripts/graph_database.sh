#!/bin/bash

# graph_database.sh
# Downloads CSV and executes the graph database ingestion script

# Log file for detailed script execution
LOG_FILE="/home/azureuser/graph_database_ingestion_log.txt"

# Log file to store script execution time
GRAPH_TIME_LOG="/home/azureuser/graph_database_time_calculation_log.txt"

# CSV download settings
CSV_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/all_graphdb_export.csv?sp=r&st=2025-07-20T16:52:09Z&se=2026-04-10T01:07:09Z&spr=https&sv=2024-11-04&sr=b&sig=9Hve94kJ1iWAm2FKvmSmDDenvCAze520cSRdKeKByhE%3D"
CSV_FILE="/home/azureuser/all_graphdb_export.csv"

# Virtual environment path
VENV_PATH="/home/azureuser/.venv"

# Python script path
SCRIPT_PATH="/home/azureuser/scripts/graph_database_ingestion.py"

echo "==================== Starting Graph DB Ingestion ====================" | tee -a "$LOG_FILE"
START_TIME=$(date +%s)
echo "Start Time: $(date -d @$START_TIME)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Step 1: Download CSV file
echo "📥 Downloading all_graphdb_export.csv..." | tee -a "$LOG_FILE"
if aria2c -c -x 16 -s 16 -d "/home/azureuser" -o "all_graphdb_export.csv" "$CSV_URL"; then
    echo "✅ CSV downloaded successfully to $CSV_FILE." | tee -a "$LOG_FILE"
else
    echo "❌ Failed to download CSV from blob storage. Exiting." | tee -a "$LOG_FILE"
    STATUS="CSV Download Failed"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    echo "End Time   : $(date -d @$END_TIME)" >> "$GRAPH_TIME_LOG"
    echo "Status     : $STATUS" >> "$GRAPH_TIME_LOG"
    echo "Total Time : $TOTAL_TIME seconds" >> "$GRAPH_TIME_LOG"
    exit 1
fi

# Step 2: Check if CSV exists
if [ ! -f "$CSV_FILE" ]; then
    echo "❌ CSV file not found at $CSV_FILE" | tee -a "$LOG_FILE"
    STATUS="CSV Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    echo "End Time   : $(date -d @$END_TIME)" >> "$GRAPH_TIME_LOG"
    echo "Status     : $STATUS" >> "$GRAPH_TIME_LOG"
    echo "Total Time : $TOTAL_TIME seconds" >> "$GRAPH_TIME_LOG"
    exit 1
fi

# Step 3: Check if ingestion script exists
if [ ! -f "$SCRIPT_PATH" ]; then
    echo "❌ Ingestion script not found at $SCRIPT_PATH" | tee -a "$LOG_FILE"
    STATUS="Script Not Found"
    END_TIME=$(date +%s)
    TOTAL_TIME=$((END_TIME - START_TIME))
    echo "End Time   : $(date -d @$END_TIME)" >> "$GRAPH_TIME_LOG"
    echo "Status     : $STATUS" >> "$GRAPH_TIME_LOG"
    echo "Total Time : $TOTAL_TIME seconds" >> "$GRAPH_TIME_LOG"
    exit 1
fi

# Step 4: Run the Python script using virtualenv
echo "🚀 Executing graph database ingestion script..." | tee -a "$LOG_FILE"
sudo -u azureuser bash -c "
    source $VENV_PATH/bin/activate
    python $SCRIPT_PATH
" >> "$LOG_FILE" 2>&1

# Step 5: Log success/failure
if [ $? -eq 0 ]; then
    echo "✅ Graph DB ingestion completed successfully." | tee -a "$LOG_FILE"
    STATUS="Success"
else
    echo "❌ Graph DB ingestion failed. Check logs for more info." | tee -a "$LOG_FILE"
    STATUS="Failed"
fi

END_TIME=$(date +%s)
TOTAL_TIME=$((END_TIME - START_TIME))

echo "" | tee -a "$LOG_FILE"
echo "End Time: $(date -d @$END_TIME)" | tee -a "$LOG_FILE"
echo "Total Execution Time: $TOTAL_TIME seconds" | tee -a "$LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$LOG_FILE"

# Write to separate time log
echo "==================== Graph DB Ingestion Time Summary ====================" >> "$GRAPH_TIME_LOG"
echo "Start Time : $(date -d @$START_TIME)" >> "$GRAPH_TIME_LOG"
echo "End Time   : $(date -d @$END_TIME)" >> "$GRAPH_TIME_LOG"
echo "Status     : $STATUS" >> "$GRAPH_TIME_LOG"
echo "Total Time : $TOTAL_TIME seconds" >> "$GRAPH_TIME_LOG"
