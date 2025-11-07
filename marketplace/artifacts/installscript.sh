#!/bin/bash

# Exit on any error
set -e
set -euo pipefail

# Enable debugging output
set -x

# Create time calculation log file
TIME_LOG="/home/azureuser/time_calculation.txt"
echo "Time Calculation for entire installation process:" > "$TIME_LOG"

# Start time for the entire installation process
INSTALL_SCRIPT_START_TIME=$(date +%s)


# Update package list
sudo apt-get update -y

# Install dependencies with non-interactive mode
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y postgresql-client
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y unzip
# sudo DEBIAN_FRONTEND=noninteractive apt-get install -y build-essential gcc g++ python3-dev

# Install axel and aria2 for faster downloads
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y axel aria2

# Install Python-related packages
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3 \
    python3-dev \
    python3-full \
    python3-venv \
    python3-pip \
    build-essential \
    gcc \
    g++ \
    unzip \
    curl \
    gnupg \
    lsb-release \
    wget


sudo DEBIAN_FRONTEND=noninteractive apt-get install -y openjdk-17-jdk



# Create the 'test' directory at /home/azureuser/
mkdir -p /home/azureuser/testing_landing
mkdir -p /home/azureuser/testing_landing/tmp_dir
mkdir -p /home/azureuser/testing_landing/upload_directory
mkdir -p /home/azureuser/testing_landing/doc_compare
mkdir -p /home/azureuser/testing_landing/doc_compare/result
mkdir -p /home/azureuser/pdfs
mkdir -p /home/azureuser/testing_landing/upload_directory/landing_folder

# ✅ Fix permissions for all folders to allow writing by 'azureuser'
sudo chown -R azureuser:azureuser /home/azureuser/testing_landing
sudo chmod -R 755 /home/azureuser/testing_landing


sudo apt-get install -y cron
sudo systemctl enable cron
sudo systemctl start cron

sudo DEBIAN_FRONTEND=noninteractive apt-get install -y cockpit
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y cockpit-pcp
sudo systemctl enable --now cockpit.socket


# Required variables
openaiEndpoint=$1
openaiKey=$2
azureSearchEndpoint=$3
azureSearchKey=$4
docIntelligenceEndpoint=$5
docIntelligenceKey=$6
postgresHost=$7
dnsName=$8
clientID=$9
clientSecretKey=${10}
tenantID=${11}
emailID=${12}
resourceGroup=${13}
applicationName=${14}
subscriptionID=${15}
managedApplicationName=${16}
checklistCreationModelName=${17}
compareDocumentModelName=${18}
questionAnsweringModelName=${19}
referenceChangesModelName=${20}
checklistCreationEndpointName=${21}
compareDocumentEndpointName=${22}
questionAnsweringEndpointName=${23}
referenceChangesEndpointName=${24}
checklistCreationEndpoint=${25}
checklistCreationApiKey=${26}
compareDocumentEndpoint=${27}
compareDocumentApiKey=${28}
questionAnsweringEndpoint=${29}
questionAnsweringApiKey=${30}
referenceChangesEndpoint=${31}
referenceChangesApiKey=${32}
enabledRegulatorsCsv=${33}
defaultModelEndpointName=${34}
defaultModelApiKey=${35}


# Check if required values are passed
if [[ -z "$openaiEndpoint" || -z "$openaiKey" || 
    -z "$azureSearchEndpoint" || -z "$azureSearchKey" || 
    -z "$postgresHost" || -z "$dnsName" || 
    -z "$clientID" || -z "$clientSecretKey" || 
    -z "$tenantID" || -z "$emailID" || 
    -z "$resourceGroup" || -z "$applicationName"  || 
    -z "$subscriptionID" || -z "$managedApplicationName" || 
    -z "$checklistCreationModelName" || -z "$compareDocumentModelName" || 
    -z "$questionAnsweringModelName" || -z "$referenceChangesModelName" || 
    -z "$checklistCreationEndpointName" || -z "$compareDocumentEndpointName" || 
    -z "$questionAnsweringEndpointName" || -z "$referenceChangesEndpointName" || 
    -z "$docIntelligenceEndpoint" || -z "$docIntelligenceKey" || 
    -z "$checklistCreationEndpoint" || -z "$checklistCreationApiKey" || 
    -z "$compareDocumentEndpoint" || -z "$compareDocumentApiKey" || 
    -z "$questionAnsweringEndpoint" || -z "$questionAnsweringApiKey" ||
    -z "$referenceChangesEndpoint" || -z "$referenceChangesApiKey" ||
    -z "$enabledRegulatorsCsv" || -z "$defaultModelEndpointName"  || -z "$defaultModelApiKey" ]]; then
    echo "Error: One or more required parameters are missing. Exiting installation."
    echo "Parameters received:"
    echo "openaiEndpoint: $openaiEndpoint"
    echo "openaiKey: $openaiKey"
    echo "azureSearchEndpoint: $azureSearchEndpoint"
    echo "azureSearchKey: $azureSearchKey"
    echo "postgresHost: $postgresHost"
    echo "dnsName: $dnsName"
    echo "clientID: $clientID"
    echo "clientSecretKey: $clientSecretKey"
    echo "tenantID: $tenantID"
    echo "emailID: $emailID"
    echo "resourceGroup: $resourceGroup"
    echo "applicationName: $applicationName"
    echo "subscriptionID: $subscriptionID"
    echo "managedApplicationName: $managedApplicationName"
    echo "checklistCreationModelName: $checklistCreationModelName"
    echo "compareDocumentModelName: $compareDocumentModelName"
    echo "questionAnsweringModelName: $questionAnsweringModelName"
    echo "referenceChangesModelName: $referenceChangesModelName"
    echo "checklistCreationEndpointName: $checklistCreationEndpointName"
    echo "compareDocumentEndpointName: $compareDocumentEndpointName"
    echo "questionAnsweringEndpointName: $questionAnsweringEndpointName"
    echo "referenceChangesEndpointName: $referenceChangesEndpointName"
    echo "docIntelligenceEndpoint: $docIntelligenceEndpoint"
    echo "docIntelligenceKey: $docIntelligenceKey"
    echo "checklistCreationEndpoint: $checklistCreationEndpoint"
    echo "checklistCreationApiKey: $checklistCreationApiKey"
    echo "compareDocumentEndpoint: $compareDocumentEndpoint"
    echo "compareDocumentApiKey: $compareDocumentApiKey"
    echo "questionAnsweringEndpoint: $questionAnsweringEndpoint"
    echo "questionAnsweringApiKey: $questionAnsweringApiKey"
    echo "referenceChangesEndpoint: $referenceChangesEndpoint"
    echo "referenceChangesApiKey: $referenceChangesApiKey"
    echo "enabledRegulatorsCsv: $enabledRegulatorsCsv"
    echo "defaultModelEndpointName: $defaultModelEndpointName"
    echo "defaultModelApiKey: $defaultModelApiKey"
    exit 1
fi



CONFIG_FILE="/home/azureuser/config.toml"

# Write TOML formatted content to the file
echo "dnsName = \"$dnsName\"" >> "$CONFIG_FILE"
echo "openaiEndpoint = \"$openaiEndpoint\"" >> "$CONFIG_FILE"
echo "openaiKey = \"$openaiKey\"" >> "$CONFIG_FILE"
echo "azureSearchEndpoint = \"$azureSearchEndpoint\"" >> "$CONFIG_FILE"
echo "azureSearchKey = \"$azureSearchKey\"" >> "$CONFIG_FILE"
echo "postgresHost = \"$postgresHost\"" >> "$CONFIG_FILE"
echo "clientID = \"$clientID\"" >> "$CONFIG_FILE"
echo "clientSecretKey = \"$clientSecretKey\"" >> "$CONFIG_FILE"
echo "tenantID = \"$tenantID\"" >> "$CONFIG_FILE"
echo "emailID = \"$emailID\"" >> "$CONFIG_FILE"
echo "resourceGroup = \"$resourceGroup\"" >> "$CONFIG_FILE"
echo "applicationName = \"$applicationName\"" >> "$CONFIG_FILE"
echo "subscriptionID = \"$subscriptionID\"" >> "$CONFIG_FILE"
echo "managedApplicationName = \"$managedApplicationName\"" >> "$CONFIG_FILE"
echo "checklistCreationModelName = \"$checklistCreationModelName\"" >> "$CONFIG_FILE"
echo "compareDocumentModelName = \"$compareDocumentModelName\"" >> "$CONFIG_FILE"
echo "questionAnsweringModelName = \"$questionAnsweringModelName\"" >> "$CONFIG_FILE"
echo "referenceChangesModelName = \"$referenceChangesModelName\"" >> "$CONFIG_FILE"
echo "checklistCreationEndpointName = \"$checklistCreationEndpointName\"" >> "$CONFIG_FILE"
echo "compareDocumentEndpointName = \"$compareDocumentEndpointName\"" >> "$CONFIG_FILE"
echo "questionAnsweringEndpointName = \"$questionAnsweringEndpointName\"" >> "$CONFIG_FILE"
echo "referenceChangesEndpointName = \"$referenceChangesEndpointName\"" >> "$CONFIG_FILE"
echo "docIntelligenceEndpoint = \"$docIntelligenceEndpoint\"" >> "$CONFIG_FILE"
echo "docIntelligenceKey = \"$docIntelligenceKey\"" >> "$CONFIG_FILE"
echo "checklistCreationEndpoint = \"$checklistCreationEndpoint\"" >> "$CONFIG_FILE"
echo "checklistCreationApiKey = \"$checklistCreationApiKey\"" >> "$CONFIG_FILE"
echo "compareDocumentEndpoint = \"$compareDocumentEndpoint\"" >> "$CONFIG_FILE"
echo "compareDocumentApiKey = \"$compareDocumentApiKey\"" >> "$CONFIG_FILE"
echo "questionAnsweringEndpoint = \"$questionAnsweringEndpoint\"" >> "$CONFIG_FILE"
echo "questionAnsweringApiKey = \"$questionAnsweringApiKey\"" >> "$CONFIG_FILE"
echo "referenceChangesEndpoint = \"$referenceChangesEndpoint\"" >> "$CONFIG_FILE"
echo "referenceChangesApiKey = \"$referenceChangesApiKey\"" >> "$CONFIG_FILE"
# ✅ Replace the old CSV line with this safe version
# Clean up CSV string and convert to TOML array
IFS=',' read -ra REGULATORS <<< "$enabledRegulatorsCsv"
formatted_regulators=$(printf '"%s", ' "${REGULATORS[@]}")
formatted_regulators="[${formatted_regulators%, }]"
echo "enabledRegulators = $formatted_regulators" >> "$CONFIG_FILE"
echo "defaultModelEndpointName = \"$defaultModelEndpointName\"" >> "$CONFIG_FILE"
echo "defaultModelApiKey = \"$defaultModelApiKey\"" >> "$CONFIG_FILE"



# Ensure /var/lib/waagent/custom-script has correct permissions
sudo chown -R azureuser:azureuser /var/lib/waagent/custom-script/
sudo chmod -R u+rwx /var/lib/waagent/custom-script/


# ✅ Also fix permissions for the active download directory to avoid PermissionError in conda run
sudo chown -R azureuser:azureuser /var/lib/waagent/custom-script/download/0
sudo chmod -R u+rwx /var/lib/waagent/custom-script/download/0


sudo chmod -R u+w /var/lib/waagent/custom-script/download/0/
sudo chown -R azureuser:azureuser /var/lib/waagent/custom-script/download/0/


# Define storage base details and split SAS token
storing1="enterprisellmstorage"
containering1="isg-deployment-withservice-testing-uv"

# Construct complete blob URLs using split variables
complieaze_installation_toki1="?sp=r&st=2025-07-29T08:22:13Z&se=2026-09-20T16:37:13Z&spr=https&sv=2024-11-04&sr=b&sig=3Q1LyWqaD3y9b4mlFKRSOzWBiGKucEq%2FYQQvky%2FzN%2BU%3D"
complieaze_installation="https://${storing1}.blob.core.windows.net/${containering1}/complieaze_installation.zip${complieaze_installation_toki1}"

# exe_installation_toki2="?sp=r&st=2025-07-02T09:55:22Z&se=2027-03-16T17:55:22Z&spr=https&sv=2024-11-04&sr=b&sig=AkkUl8o0WUqfRunnD2rX%2F6q%2BhfDLpT1Q4DcpnpJ4zus%3D"
# exe_installation="https://${storing1}.blob.core.windows.net/${containering1}/exe.zip${exe_installation_toki2}"


echo "Downloading... complieaze_installation files"
sudo -u azureuser aria2c -c -x 16 -s 16 -d "/home/azureuser" -o "complieaze_installation.zip" "$complieaze_installation"

# echo "Downloading... exe"
# sudo -u azureuser aria2c -c -x 16 -s 16 -d "/home/azureuser" -o "exe.zip" "$exe_installation"


sudo -u azureuser unzip /home/azureuser/complieaze_installation.zip -d /home/azureuser/
# sudo -u azureuser unzip /home/azureuser/exe.zip -d /home/azureuser/

sudo -u azureuser rm -r /home/azureuser/complieaze_installation.zip 
# sudo -u azureuser rm -r /home/azureuser/exe.zip

sudo -u azureuser mv /home/azureuser/complieaze_installation/* /home/azureuser/
# sudo -u azureuser mv /home/azureuser/exe/*  /home/azureuser/

sudo -u azureuser rm -r /home/azureuser/complieaze_installation
# sudo -u azureuser rm -r /home/azureuser/exe

# Make scripts executable
find /home/azureuser/scripts/ -type f -exec chmod +x {} \;




AZURE_HOME="/home/azureuser"
LOG_FILE="$AZURE_HOME/graph_database_ingestion_log.txt"
GRAPH_TIME_LOG="$AZURE_HOME/graph_database_time_calculation_log.txt"



# -------------------------------
# UV installation (measuring execution time and logging to file)
# -------------------------------
echo "Installing UV..."
UV_LOG="/home/azureuser/uv_install.txt"
START_TIME=$(date +%s)  # Start time before execution
sudo -u azureuser bash /home/azureuser/scripts/uv_install.sh 2>&1 | tee -a "$UV_LOG"
END_TIME=$(date +%s)  # End time after execution
ELAPSED_TIME=$((END_TIME - START_TIME))  # Calculate elapsed time in seconds
echo "UV installation completed in $ELAPSED_TIME seconds. Log: $UV_LOG" | tee -a "$UV_LOG"


# # -------------------------------
# # Running One-time Restore and Ingest Cron Job
# # -------------------------------
# echo "Setting up one-time cron job for Restore + Ingest..."
# RESTORE_CRON_LOG="/home/azureuser/restore_and_ingest_cron_setup.txt"
# START_TIME=$(date +%s)
# sudo -u azureuser bash /home/azureuser/scripts/restore_and_ingest_cron_job.sh 2>&1 | tee -a "$RESTORE_CRON_LOG"
# END_TIME=$(date +%s)
# ELAPSED_TIME=$((END_TIME - START_TIME))
# echo "Restore & Ingest cron job setup completed in $ELAPSED_TIME seconds. Log: $RESTORE_CRON_LOG" | tee -a "$RESTORE_CRON_LOG"


# -------------------------------
# Running One-time Restore and Ingest (in background after 3 seconds)
# -------------------------------
echo "Setting up one-time restore and ingest job with 3s delay..."
RESTORE_CRON_LOG="/home/azureuser/restore_and_ingest_setup.txt"
(
    sleep 3
    echo "Starting restore_and_ingest.sh after 3-second delay..." >> "$RESTORE_CRON_LOG"
    START_TIME=$(date +%s)
    set +e
    sudo -u azureuser bash /home/azureuser/scripts/restore_and_ingest.sh >> "$RESTORE_CRON_LOG" 2>&1
    EXIT_CODE=$?
    END_TIME=$(date +%s)
    ELAPSED_TIME=$((END_TIME - START_TIME))

    if [[ $EXIT_CODE -ne 0 ]]; then
        echo "❌ restore_and_ingest.sh failed with exit code $EXIT_CODE after $ELAPSED_TIME seconds." >> "$RESTORE_CRON_LOG"
    else
        echo "✅ restore_and_ingest.sh completed successfully in $ELAPSED_TIME seconds." >> "$RESTORE_CRON_LOG"
    fi
) &





# -------------------------------
# Running Python files (measuring execution time and logging to file)
# -------------------------------
echo "Running python files..."
PYTHON_LOG="/home/azureuser/run_python_file.txt"
START_TIME=$(date +%s)  # Start time before execution
sudo -u azureuser bash /home/azureuser/scripts/run_python_file.sh 2>&1 | tee -a "$PYTHON_LOG"
END_TIME=$(date +%s)  # End time after execution
ELAPSED_TIME=$((END_TIME - START_TIME))  # Calculate elapsed time in seconds
echo "Python scripts executed in $ELAPSED_TIME seconds. Log: $PYTHON_LOG" | tee -a "$PYTHON_LOG"




# -------------------------------
# Parallel Job 1: Neo4j Install (measuring execution time and logging to file)
# -------------------------------
echo "Installing Neo4j..."
NEO4J_LOG="/home/azureuser/neo4j_install.txt"
(
    START_TIME=$(date +%s)
    if ! sudo bash /home/azureuser/scripts/install_neo4j.sh 2>&1 | tee -a "$NEO4J_LOG"; then
        echo "Neo4j installation failed. Log: $NEO4J_LOG" | tee -a "$NEO4J_LOG"
        exit 1
    fi
    END_TIME=$(date +%s)
    ELAPSED_TIME=$((END_TIME - START_TIME))
    echo "Neo4j installation completed in $ELAPSED_TIME seconds. Log: $NEO4J_LOG" | tee -a "$NEO4J_LOG"
) &

# -------------------------------
# Parallel Job 2: SSL Certificate Installation (measuring execution time and logging to file)
# -------------------------------
echo "SSL certification installation..."
SSL_LOG="/home/azureuser/ssl_certificate.txt"
(
    START_TIME=$(date +%s)
    sudo -u azureuser /home/azureuser/scripts/ssl_certificate_script.sh 2>&1 | tee -a "$SSL_LOG"
    END_TIME=$(date +%s)
    ELAPSED_TIME=$((END_TIME - START_TIME))
    echo "SSL certificate installation completed in $ELAPSED_TIME seconds. Log: $SSL_LOG" | tee -a "$SSL_LOG"
) &

# 🕒 Wait for all background jobs to complete
wait
echo "✅ All parallel jobs completed."


# # -------------------------------
# # Parallel Job 2: One-time Chrome Setup Cron Job
# # -------------------------------
# echo "Setting up one-time cron job for Chrome installation..."
# CHROME_CRON_LOG="/home/azureuser/chrome_cron_setup.txt"
# # (
# START_TIME=$(date +%s)
# sudo -u azureuser bash /home/azureuser/scripts/install_chrome_cron_job.sh 2>&1 | tee -a "$CHROME_CRON_LOG"
# END_TIME=$(date +%s)
# ELAPSED_TIME=$((END_TIME - START_TIME))
# echo "Chrome cron setup completed in $ELAPSED_TIME seconds. Log: $CHROME_CRON_LOG" | tee -a "$CHROME_CRON_LOG"
# # ) &



# # -------------------------------
# # One-time Chrome Setup (in background after 60 seconds)
# # -------------------------------
# echo "Setting up one-time Chrome installation with 60s delay..."
# CHROME_CRON_LOG="/home/azureuser/install_chrome_setup.txt"
# (
#     sleep 60
#     echo "Starting install_chrome.sh after 60-second delay..." >> "$CHROME_CRON_LOG"
#     START_TIME=$(date +%s)
#     sudo -u azureuser bash /home/azureuser/scripts/install_chrome.sh >> "$CHROME_CRON_LOG" 2>&1
#     END_TIME=$(date +%s)
#     ELAPSED_TIME=$((END_TIME - START_TIME))
#     echo "Chrome setup completed in $ELAPSED_TIME seconds. Log: $CHROME_CRON_LOG" >> "$CHROME_CRON_LOG"
# ) &


# -------------------------------
# One-time Chrome Setup (in background after 60 seconds)
# -------------------------------
echo "Setting up one-time Chrome installation with 60s delay..."
CHROME_CRON_LOG="/home/azureuser/install_chrome_setup.txt"
(
    sleep 60
    echo "Starting install_chrome.sh after 60-second delay..." >> "$CHROME_CRON_LOG"
    START_TIME=$(date +%s)
    set +e
    sudo -u azureuser bash /home/azureuser/scripts/install_chrome.sh >> "$CHROME_CRON_LOG" 2>&1
    EXIT_CODE=$?
    END_TIME=$(date +%s)
    ELAPSED_TIME=$((END_TIME - START_TIME))
    if [[ $EXIT_CODE -ne 0 ]]; then
        echo "❌ install_chrome.sh failed with exit code $EXIT_CODE after $ELAPSED_TIME seconds." >> "$CHROME_CRON_LOG"
    else
        echo "✅ install_chrome.sh completed successfully in $ELAPSED_TIME seconds." >> "$CHROME_CRON_LOG"
    fi
) &



# # -------------------------------
# # Parallel Job 3: Pipeline Cron (measuring execution time and logging to file)
# # -------------------------------
# echo "Setting up cron jobs for the pipeline..."
# CRON_JOB_LOG="/home/azureuser/datapipeline_cron_job_setup.txt"
# (
#     START_TIME=$(date +%s)
#     sudo bash /home/azureuser/scripts/datapipeline_cron_job_setup.sh 2>&1 | tee -a "$CRON_JOB_LOG"
#     END_TIME=$(date +%s)
#     ELAPSED_TIME=$((END_TIME - START_TIME))
#     echo "Pipeline cron job setup completed in $ELAPSED_TIME seconds. Log: $CRON_JOB_LOG" | tee -a "$CRON_JOB_LOG"
# ) &


# -------------------------------
# Parallel Job X: Run All Incrementals Cron Setup (measuring execution time and logging to file)
# -------------------------------
echo "Setting up cron job for run_all_incrementals..."
RUN_ALL_INCREMENTALS_CRON_LOG="/home/azureuser/run_all_incrementals_cron_job_setup.txt"
(
    START_TIME=$(date +%s)
    # sudo bash /home/azureuser/scripts/setup_run_all_incrementals_cron.sh 2>&1 | tee -a "$RUN_ALL_INCREMENTALS_CRON_LOG"
    bash /home/azureuser/scripts/setup_run_all_incrementals_cron.sh 2>&1 | tee -a "$RUN_ALL_INCREMENTALS_CRON_LOG"
    END_TIME=$(date +%s)
    ELAPSED_TIME=$((END_TIME - START_TIME))
    echo "Run All Incrementals cron job setup completed in $ELAPSED_TIME seconds. Log: $RUN_ALL_INCREMENTALS_CRON_LOG" | tee -a "$RUN_ALL_INCREMENTALS_CRON_LOG"
) &

# -------------------------------
# Parallel Job 4: Usage Billing Cron (measuring execution time and logging to file)
# -------------------------------
echo "Setting up cron job for Azure Usage Billing..."
USAGE_CRON_LOG="/home/azureuser/usage_billing_cron_setup.txt"
# (
START_TIME=$(date +%s)
sudo -u azureuser bash /home/azureuser/scripts/usage_billing_cron_job.sh 2>&1 | tee -a "$USAGE_CRON_LOG"
END_TIME=$(date +%s)
ELAPSED_TIME=$((END_TIME - START_TIME))
echo "Usage Billing cron job setup completed in $ELAPSED_TIME seconds. Log: $USAGE_CRON_LOG" | tee -a "$USAGE_CRON_LOG"
# ) &

# -------------------------------
# Parallel Job 5: SSL Renew Cron (measuring execution time and logging to file)
# -------------------------------
echo "Setting up cron job for SSL Certificate Renewal..."
SSL_RENEW_CRON_LOG="/home/azureuser/ssl_renew_cron_setup.txt"
# (
START_TIME=$(date +%s)
sudo -u azureuser bash /home/azureuser/scripts/ssl_renew_certificate_cron_job.sh 2>&1 | tee -a "$SSL_RENEW_CRON_LOG"
END_TIME=$(date +%s)
ELAPSED_TIME=$((END_TIME - START_TIME))
echo "SSL renew cron job setup completed in $ELAPSED_TIME seconds. Log: $SSL_RENEW_CRON_LOG" | tee -a "$SSL_RENEW_CRON_LOG"
# ) &



# -------------------------------
# One-time Graph Database Ingestion (Background Process)
# -------------------------------
echo "Setting up one-time cron job for Graph Database Ingestion..."
GRAPH_CRON_LOG="/home/azureuser/graph_database_setup.txt"
(
    sleep 3
    echo "Starting graph_database.sh in background..." >> "$GRAPH_CRON_LOG"
    START_TIME=$(date +%s)
    set +e
    sudo -u azureuser bash /home/azureuser/scripts/graph_database.sh $LOG_FILE $GRAPH_TIME_LOG  >> "$GRAPH_CRON_LOG" 2>&1
    EXIT_CODE=$?
    END_TIME=$(date +%s)
    ELAPSED_TIME=$((END_TIME - START_TIME))

    if [[ $EXIT_CODE -ne 0 ]]; then
        echo "❌ graph_database.sh failed with exit code $EXIT_CODE after $ELAPSED_TIME seconds." >> "$GRAPH_CRON_LOG"
    else
        echo "✅ graph_database.sh completed successfully in $ELAPSED_TIME seconds." >> "$GRAPH_CRON_LOG"
    fi
) &


# -------------------------------
# One-time Vector Database Migration (Background Process with 3-second Delay)
# -------------------------------
echo "Scheduling vector_database.sh to run in the background after a 3-second delay..."
VECTOR_CRON_LOG="/home/azureuser/vector_database_setup.txt"
(
    sleep 3
    echo "Starting vector_database.sh after 3-second delay..." >> "$VECTOR_CRON_LOG"
    START_TIME=$(date +%s)
    set +e
    sudo -u azureuser bash /home/azureuser/scripts/vector_database.sh >> "$VECTOR_CRON_LOG" 2>&1
    EXIT_CODE=$?
    END_TIME=$(date +%s)
    ELAPSED_TIME=$((END_TIME - START_TIME))

    if [[ $EXIT_CODE -ne 0 ]]; then
        echo "❌ vector_database.sh failed with exit code $EXIT_CODE after $ELAPSED_TIME seconds." >> "$VECTOR_CRON_LOG"
    else
        echo "✅ vector_database.sh completed successfully in $ELAPSED_TIME seconds." >> "$VECTOR_CRON_LOG"
    fi
) &





# -------------------------------
# Running Complieaze Webapp (measuring execution time and logging to file)
# -------------------------------
echo "Running Complieaze webapp..."
COMPLIEAZE_LOG="/home/azureuser/complieaze_service.txt"
START_TIME=$(date +%s)  # Start time before execution
sudo bash /home/azureuser/scripts/setup_complieaze_service.sh 2>&1 | tee -a "$COMPLIEAZE_LOG"
END_TIME=$(date +%s)  # End time after execution
ELAPSED_TIME=$((END_TIME - START_TIME))  # Calculate elapsed time in seconds
echo "Complieaze service executed in $ELAPSED_TIME seconds. Log: $COMPLIEAZE_LOG" | tee -a "$COMPLIEAZE_LOG"

# -------------------------------
# SSL renew script (measuring execution time and logging to file)
# -------------------------------
echo "Setting up cron job for the pipeline..."
SSL_RENEW_LOG="/home/azureuser/ssl_renew.txt"
START_TIME=$(date +%s)  # Start time before execution
sudo bash /home/azureuser/scripts/ssl_renew_script.sh 2>&1 | tee -a "$SSL_RENEW_LOG"
END_TIME=$(date +%s)  # End time after execution
ELAPSED_TIME=$((END_TIME - START_TIME))  # Calculate elapsed time in seconds
echo "SSL renew cron job setup completed in $ELAPSED_TIME seconds. Log: $SSL_RENEW_LOG" | tee -a "$SSL_RENEW_LOG"


# Total Execution Time after all steps
INSTALL_SCRIPT_END_TIME=$(date +%s)
TOTAL_ELAPSED_TIME=$((INSTALL_SCRIPT_END_TIME - INSTALL_SCRIPT_START_TIME)) # Time from start to last script

echo "Total execution time: $TOTAL_ELAPSED_TIME seconds." | tee -a "$TIME_LOG"



