#!/bin/bash

# Use the same log file as install_script.sh
LOG_FILE="/home/azureuser/remaining_database_update_setup.txt"

echo "Starting SEBI Data Ingestion..." | tee -a "$LOG_FILE"

# SEBI Data Ingestion (Only for Vector)
if sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/sebi_data_ingestion_config.toml" -t "ingest_dump_data" -d "vector" >> "$LOG_FILE" 2>&1; then
    echo "SEBI Data Ingestion Completed Successfully!" | tee -a "$LOG_FILE"
else
    echo "SEBI Data Ingestion Failed. Check logs." | tee -a "$LOG_FILE"
    exit 
fi

# Remove the cron job after execution (if it was scheduled separately)
echo "Removing the one-time cron job..." | tee -a "$LOG_FILE"
crontab -l | grep -v "remaining_database_update_setup.sh" | crontab -

echo "Cron job removed. SEBI ingestion completed successfully!" | tee -a "$LOG_FILE"
    