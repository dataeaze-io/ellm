#!/bin/bash

# Paths
AZURE_HOME="/home/azureuser"
LOG_FILE="$AZURE_HOME/restore_and_ingest_log.txt"
TIME_LOG="$AZURE_HOME/restore_and_ingest_time_log.txt"
ZIP_FILE="$AZURE_HOME/complieaze_data.zip"
TARGET_DIR="$AZURE_HOME"
VENV_PATH="$AZURE_HOME/.venv"
PG_VERSION=17
CONFIG_PATH="$AZURE_HOME/config/azure_config.toml"
SECRETS_PATH="$AZURE_HOME/config/.secrets.toml"
DIST_DIR="$AZURE_HOME/scripts/dist"

RESTORE_INGEST_START_TIME=$(date +%s)

# Step 0: Ensure correct permissions
echo "Ensuring necessary directories exist with correct permissions..." | tee -a "$LOG_FILE"
sudo chown -R azureuser:azureuser "$AZURE_HOME/data/"
sudo chmod -R 755 "$AZURE_HOME/data/"
sudo chmod -R 755 "$TARGET_DIR"

echo "==================== Starting Database Restore ====================" | tee -a "$LOG_FILE"
echo "Timestamp: $(date)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Step 1: Download ZIP
echo "📥 Downloading complieaze_data.zip..." | tee -a "$LOG_FILE"
ZIP_DOWNLOAD_START_TIME=$(date +%s)

if aria2c -c -x 16 -s 16 -d "$AZURE_HOME" -o "complieaze_data.zip" "https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/complieaze_data.zip?sp=r&st=2025-07-09T09:45:34Z&se=2027-01-22T17:45:34Z&spr=https&sv=2024-11-04&sr=b&sig=Tfs94tr001cvEyfjMX074UBciPX0z7%2BozsAfHAh6HSQ%3D"; then
    ZIP_DOWNLOAD_END_TIME=$(date +%s)
    ZIP_DOWNLOAD_DURATION=$((ZIP_DOWNLOAD_END_TIME - ZIP_DOWNLOAD_START_TIME))
    echo "✅ ZIP download successful. Time taken: $ZIP_DOWNLOAD_DURATION seconds." | tee -a "$LOG_FILE"
else
    echo "❌ ZIP download failed." | tee -a "$LOG_FILE"
    exit 1
fi

# Step 2: Validate ZIP exists
if [ ! -f "$ZIP_FILE" ]; then
    echo "❌ ZIP file not found at $ZIP_FILE" | tee -a "$LOG_FILE"
    exit 1
fi

# Step 3: Unzip
echo "📦 Unzipping to $TARGET_DIR..." | tee -a "$LOG_FILE"
UNZIP_START_TIME=$(date +%s)

if unzip -o "$ZIP_FILE" -d "$TARGET_DIR" >> "$LOG_FILE" 2>&1; then
    UNZIP_END_TIME=$(date +%s)
    UNZIP_DURATION=$((UNZIP_END_TIME - UNZIP_START_TIME))
    echo "✅ Unzip successful. Time taken: $UNZIP_DURATION seconds." | tee -a "$LOG_FILE"
    rm -f "$ZIP_FILE"
    echo "🔧 Fixing permissions..." | tee -a "$LOG_FILE"
    sudo chown -R azureuser:azureuser "$TARGET_DIR"
    sudo chmod -R 755 "$TARGET_DIR"
else
    echo "❌ Unzip failed. Exiting." | tee -a "$LOG_FILE"
    exit 1
fi

# Step 4: Install .whl
echo "📦 Installing .whl package..." | tee -a "$LOG_FILE"
INSTALL_START_TIME=$(date +%s)

sudo -u azureuser HOME=$AZURE_HOME bash -c "
  cd $AZURE_HOME
  source $VENV_PATH/bin/activate
  uv pip install $DIST_DIR/*.whl
" >> "$LOG_FILE" 2>&1

INSTALL_END_TIME=$(date +%s)
INSTALL_DURATION=$((INSTALL_END_TIME - INSTALL_START_TIME))

if [ $? -eq 0 ]; then
    echo "✅ .whl package installation successful. Time taken: $INSTALL_DURATION seconds." | tee -a "$LOG_FILE"
else
    echo "❌ .whl package installation failed. See log." | tee -a "$LOG_FILE"
    exit 1
fi

# Step 5: Run text_db_ingestion
echo "🚀 Running text_db_ingestion command..." | tee -a "$LOG_FILE"
INGESTION_START_TIME=$(date +%s)

sudo -u azureuser HOME=$AZURE_HOME bash -c "
  cd $AZURE_HOME
  source $VENV_PATH/bin/activate
  export PATH=\"/usr/lib/postgresql/$PG_VERSION/bin:\$PATH\"
  text_db_ingestion -c $CONFIG_PATH -s $SECRETS_PATH
" >> "$LOG_FILE" 2>&1

INGESTION_END_TIME=$(date +%s)
INGESTION_DURATION=$((INGESTION_END_TIME - INGESTION_START_TIME))

if [ $? -eq 0 ]; then
    echo "✅ Data ingestion completed successfully. Time taken: $INGESTION_DURATION seconds." | tee -a "$LOG_FILE"
else
    echo "❌ Ingestion failed. See log." | tee -a "$LOG_FILE"
    exit 1
fi

# Step 6: Summary
RESTORE_INGEST_END_TIME=$(date +%s)
TOTAL_DURATION=$((RESTORE_INGEST_END_TIME - RESTORE_INGEST_START_TIME))

echo "==================== Execution Time Summary ====================" | tee "$TIME_LOG"
echo "Start Time (epoch): $RESTORE_INGEST_START_TIME" | tee -a "$TIME_LOG"
echo "End Time (epoch): $RESTORE_INGEST_END_TIME" | tee -a "$TIME_LOG"
echo "Total Execution Time: $TOTAL_DURATION seconds." | tee -a "$TIME_LOG"
echo "ZIP Download Time: $ZIP_DOWNLOAD_DURATION seconds." | tee -a "$TIME_LOG"
echo "Unzipping Time: $UNZIP_DURATION seconds." | tee -a "$TIME_LOG"
echo ".whl Installation Time: $INSTALL_DURATION seconds." | tee -a "$TIME_LOG"
echo "Ingestion Command Time: $INGESTION_DURATION seconds." | tee -a "$TIME_LOG"
echo "===============================================================" | tee -a "$TIME_LOG"

echo "" | tee -a "$LOG_FILE"
echo "==================== Script Execution Finished ====================" | tee -a "$LOG_FILE"
