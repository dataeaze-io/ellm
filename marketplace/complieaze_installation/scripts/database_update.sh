#!/bin/bash

# Use a log file to track the progress and debug issues
LOG_FILE="/home/azureuser/database_update_log.txt"

echo "Starting SEBI and RBI Data Ingestion and Database Update..." | tee -a "$LOG_FILE"

# Step 0: Ensure correct directory structure exists
echo "Ensuring necessary directories exist with correct permissions..." | tee -a "$LOG_FILE"
sudo mkdir -p /home/azureuser/data/sebi_data/sebi_embeddings
sudo chown -R azureuser:azureuser /home/azureuser/data/
sudo chmod -R 755 /home/azureuser/data/


# # Step 1: Download data.zip
# echo "Downloading data.zip from the provided URL..." | tee -a "$LOG_FILE"
# if wget -O /home/azureuser/data.zip "https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/data.zip?sp=r&st=2025-01-10T12:33:12Z&se=2025-12-30T20:33:12Z&spr=https&sv=2022-11-02&sr=b&sig=43qSfg3pd%2BxqJehu%2BT6sEuHNtZ%2Bk78FjXXMgfjIPLlM%3D"; then
#     echo "Data.zip downloaded successfully." | tee -a "$LOG_FILE"
# else
#     echo "Failed to download data.zip. Exiting." | tee -a "$LOG_FILE"
#     exit 1
# fi


# Step 1: Download data.zip
echo "Downloading data.zip from the provided URL..." | tee -a "$LOG_FILE"
if wget -O /home/azureuser/data.zip "https://enterprisellmstorage.blob.core.windows.net/isg-deployment-withservice/data.zip?sp=r&st=2025-06-10T17:00:25Z&se=2027-06-25T01:00:25Z&spr=https&sv=2024-11-04&sr=b&sig=g8lY8WjynVb3xDFdmm0D2bOEkOaYJqcybX0j9OIv1zo%3D"; then
    echo "Data.zip downloaded successfully." | tee -a "$LOG_FILE"
else
    echo "Failed to download data.zip. Exiting." | tee -a "$LOG_FILE"
    exit 1
fi

# Step 2: Unzip data.zip
echo "Unzipping data.zip..." | tee -a "$LOG_FILE"
if unzip -o /home/azureuser/data.zip -d /home/azureuser/ >> "$LOG_FILE" 2>&1; then
    echo "Data.zip unzipped successfully." | tee -a "$LOG_FILE"
    rm -f /home/azureuser/data.zip

    # 📢 Add this after rm -r line (NEW!)
    echo "Fixing permissions after unzip to be extra safe..." | tee -a "$LOG_FILE"
    sudo chown -R azureuser:azureuser /home/azureuser/data/
    sudo chmod -R 755 /home/azureuser/data/
    
else
    echo "Failed to unzip data.zip. Exiting." | tee -a "$LOG_FILE"
    exit 1
fi

# Step 3: Perform data ingestion tasks
echo "Starting data ingestion tasks..." | tee -a "$LOG_FILE"

# RBI Data Ingestion (Text)
if sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/rbi_data_ingestion_config.toml" -t "ingest_dump_data" -d "text" >> "$LOG_FILE" 2>&1; then
    echo "RBI Data Ingestion (Text) completed successfully." | tee -a "$LOG_FILE"
else
    echo "RBI Data Ingestion (Text) failed. Check logs." | tee -a "$LOG_FILE"
fi

# RBI Data Ingestion (Vector)
if sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/rbi_data_ingestion_config.toml" -t "ingest_dump_data" -d "vector" >> "$LOG_FILE" 2>&1; then
    echo "RBI Data Ingestion (Vector) completed successfully." | tee -a "$LOG_FILE"
else
    echo "RBI Data Ingestion (Vector) failed. Check logs." | tee -a "$LOG_FILE"
fi

# SEBI Data Ingestion (Vector)
if sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/sebi_data_ingestion_config.toml" -t "ingest_dump_data" -d "vector" >> "$LOG_FILE" 2>&1; then
    echo "SEBI Data Ingestion (Vector) completed successfully." | tee -a "$LOG_FILE"
else
    echo "SEBI Data Ingestion (Vector) failed. Check logs." | tee -a "$LOG_FILE"
fi

# RBI Data Ingestion (Graph)
if sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/rbi_data_ingestion_config.toml" -t "ingest_dump_data" -d "graph" >> "$LOG_FILE" 2>&1; then
    echo "RBI Data Ingestion (Graph) completed successfully." | tee -a "$LOG_FILE"
else
    echo "RBI Data Ingestion (Graph) failed. Check logs." | tee -a "$LOG_FILE"
fi

# Step 4: Remove the cron job after execution
echo "Removing the one-time cron job for database_update.sh..." | tee -a "$LOG_FILE"
crontab -l | grep -v "database_update.sh" | crontab -

echo "Cron job removed. Data ingestion and database update process completed!" | tee -a "$LOG_FILE"

