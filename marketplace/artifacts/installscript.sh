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
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y build-essential gcc g++ python3-dev

# Install axel and aria2 for faster downloads
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y axel aria2

# Install Python-related packages
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3 \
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


# Required variables
openaiEndpoint=$1
openaiKey=$2
azureSearchEndpoint=$3
azureSearchKey=$4
docIntelligenceEndpoint=$5
docIntelligenceKey=$6
postgresHost=$7
dns_name=$8
client_id=$9
client_secret_key=${10}
tenant_id=${11}
email_id=${12}
resource_group=${13}
application_name=${14}
subscription_id=${15}
managed_application_name=${16}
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
enableRBI=${33}
enableSEBI=${34}
enableNPCI=${35}
enableIRDAI=${36}



# Check if required values are passed
if [[ -z "$openaiEndpoint" || -z "$openaiKey" || 
    -z "$azureSearchEndpoint" || -z "$azureSearchKey" || 
    -z "$postgresHost" || -z "$dns_name" || 
    -z "$client_id" || -z "$client_secret_key" || 
    -z "$tenant_id" || -z "$email_id" || 
    -z "$resource_group" || -z "$application_name"  || 
    -z "$subscription_id" || -z "$managed_application_name" || 
    -z "$checklistCreationModelName" || -z "$compareDocumentModelName" || 
    -z "$questionAnsweringModelName" || -z "$referenceChangesModelName" || 
    -z "$checklistCreationEndpointName" || -z "$compareDocumentEndpointName" || 
    -z "$questionAnsweringEndpointName" || -z "$referenceChangesEndpointName" || 
    -z "$docIntelligenceEndpoint" || -z "$docIntelligenceKey" || 
    -z "$checklistCreationEndpoint" || -z "$checklistCreationApiKey" || 
    -z "$compareDocumentEndpoint" || -z "$compareDocumentApiKey" || 
    -z "$questionAnsweringEndpoint" || -z "$questionAnsweringApiKey" ||
    -z "$referenceChangesEndpoint" || -z "$referenceChangesApiKey" ||
    -z "$enableRBI" || -z "$enableSEBI" || -z "$enableNPCI" || -z "$enableIRDAI" ]]; then
    echo "Error: One or more required parameters are missing. Exiting installation."
    echo "Parameters received:"
    echo "openaiEndpoint: $openaiEndpoint"
    echo "openaiKey: $openaiKey"
    echo "azureSearchEndpoint: $azureSearchEndpoint"
    echo "azureSearchKey: $azureSearchKey"
    echo "postgresHost: $postgresHost"
    echo "dns_name: $dns_name"
    echo "client_id: $client_id"
    echo "client_secret_key: $client_secret_key"
    echo "tenant_id: $tenant_id"
    echo "email_id: $email_id"
    echo "resource_group: $resource_group"
    echo "application_name: $application_name"
    echo "subscription_id: $subscription_id"
    echo "managed_application_name: $managed_application_name"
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
    echo "enableRBI: $enableRBI"
    echo "enableSEBI: $enableSEBI"
    echo "enableNPCI: $enableNPCI"
    echo "enableIRDAI: $enableIRDAI"
    exit 1
fi



CONFIG_FILE="/home/azureuser/config.toml"

# Write TOML formatted content to the file
echo "dns_name = \"$dns_name\"" >> "$CONFIG_FILE"
echo "openaiEndpoint = \"$openaiEndpoint\"" >> "$CONFIG_FILE"
echo "openaiKey = \"$openaiKey\"" >> "$CONFIG_FILE"
echo "azureSearchEndpoint = \"$azureSearchEndpoint\"" >> "$CONFIG_FILE"
echo "azureSearchKey = \"$azureSearchKey\"" >> "$CONFIG_FILE"
echo "postgresHost = \"$postgresHost\"" >> "$CONFIG_FILE"
echo "client_id = \"$client_id\"" >> "$CONFIG_FILE"
echo "client_secret_key = \"$client_secret_key\"" >> "$CONFIG_FILE"
echo "tenant_id = \"$tenant_id\"" >> "$CONFIG_FILE"
echo "email_id = \"$email_id\"" >> "$CONFIG_FILE"
echo "resource_group = \"$resource_group\"" >> "$CONFIG_FILE"
echo "application_name = \"$application_name\"" >> "$CONFIG_FILE"
echo "subscription_id = \"$subscription_id\"" >> "$CONFIG_FILE"
echo "managed_application_name = \"$managed_application_name\"" >> "$CONFIG_FILE"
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
echo "enableRBI = \"$enableRBI\"" >> "$CONFIG_FILE"
echo "enableSEBI = \"$enableSEBI\"" >> "$CONFIG_FILE"
echo "enableNPCI = \"$enableNPCI\"" >> "$CONFIG_FILE"
echo "enableIRDAI = \"$enableIRDAI\"" >> "$CONFIG_FILE"


# Ensure /var/lib/waagent/custom-script has correct permissions
sudo chown -R azureuser:azureuser /var/lib/waagent/custom-script/
sudo chmod -R u+rwx /var/lib/waagent/custom-script/


# ✅ Also fix permissions for the active download directory to avoid PermissionError in conda run
sudo chown -R azureuser:azureuser /var/lib/waagent/custom-script/download/0
sudo chmod -R u+rwx /var/lib/waagent/custom-script/download/0


# Define storage base details and split SAS token
storing1="enterprisellmstorage"
containering1="isg-deployment-withservice-testing-uv"

# Construct complete blob URLs using split variables
complieaze_installation_toki1="?sp=r&st=2025-07-23T08:25:05Z&se=2026-10-16T16:40:05Z&spr=https&sv=2024-11-04&sr=b&sig=R1gc0rxpTnRTDwAQ1Kcv%2FDi%2FFoBj5CY%2Bny6R73LKq%2Bo%3D"
complieaze_installation="https://${storing1}.blob.core.windows.net/${containering1}/complieaze_installation.zip${complieaze_installation_toki1}"

exe_installation_toki2="?sp=r&st=2025-07-02T09:55:22Z&se=2027-03-16T17:55:22Z&spr=https&sv=2024-11-04&sr=b&sig=AkkUl8o0WUqfRunnD2rX%2F6q%2BhfDLpT1Q4DcpnpJ4zus%3D"
exe_installation="https://${storing1}.blob.core.windows.net/${containering1}/exe.zip${exe_installation_toki2}"


echo "Downloading... complieaze_installation files"
sudo -u azureuser aria2c -c -x 16 -s 16 -d "/home/azureuser" -o "complieaze_installation.zip" "$complieaze_installation"

echo "Downloading... exe"
sudo -u azureuser aria2c -c -x 16 -s 16 -d "/home/azureuser" -o "exe.zip" "$exe_installation"


sudo -u azureuser unzip /home/azureuser/complieaze_installation.zip -d /home/azureuser/
sudo -u azureuser unzip /home/azureuser/exe.zip -d /home/azureuser/

sudo -u azureuser rm -r /home/azureuser/complieaze_installation.zip 
sudo -u azureuser rm -r /home/azureuser/exe.zip

sudo -u azureuser mv /home/azureuser/complieaze_installation/* /home/azureuser/
sudo -u azureuser mv /home/azureuser/exe/*  /home/azureuser/

sudo -u azureuser rm -r /home/azureuser/complieaze_installation
sudo -u azureuser rm -r /home/azureuser/exe

# Make scripts executable
find /home/azureuser/scripts/ -type f -exec chmod +x {} \;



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


# -------------------------------
# Running One-time Restore and Ingest Cron Job
# -------------------------------
echo "Setting up one-time cron job for Restore + Ingest..."
RESTORE_CRON_LOG="/home/azureuser/restore_and_ingest_cron_setup.txt"
START_TIME=$(date +%s)
sudo -u azureuser bash /home/azureuser/scripts/restore_and_ingest_cron_job.sh 2>&1 | tee -a "$RESTORE_CRON_LOG"
END_TIME=$(date +%s)
ELAPSED_TIME=$((END_TIME - START_TIME))
echo "Restore & Ingest cron job setup completed in $ELAPSED_TIME seconds. Log: $RESTORE_CRON_LOG" | tee -a "$RESTORE_CRON_LOG"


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


# -------------------------------
# Parallel Job 2: One-time Chrome Setup Cron Job
# -------------------------------
echo "Setting up one-time cron job for Chrome installation..."
CHROME_CRON_LOG="/home/azureuser/chrome_cron_setup.txt"
# (
START_TIME=$(date +%s)
sudo -u azureuser bash /home/azureuser/scripts/install_chrome_cron_job.sh 2>&1 | tee -a "$CHROME_CRON_LOG"
END_TIME=$(date +%s)
ELAPSED_TIME=$((END_TIME - START_TIME))
echo "Chrome cron setup completed in $ELAPSED_TIME seconds. Log: $CHROME_CRON_LOG" | tee -a "$CHROME_CRON_LOG"
# ) &

# -------------------------------
# Pipeline Cron (measuring execution time and logging to file)
# -------------------------------
echo "Setting up cron jobs for the pipeline..."
CRON_JOB_LOG="/home/azureuser/datapipeline_cron_job_setup.txt"
# (
START_TIME=$(date +%s)
sudo bash /home/azureuser/scripts/datapipeline_cron_job_setup.sh 2>&1 | tee -a "$CRON_JOB_LOG"
END_TIME=$(date +%s)
ELAPSED_TIME=$((END_TIME - START_TIME))
echo "Pipeline cron job setup completed in $ELAPSED_TIME seconds. Log: $CRON_JOB_LOG" | tee -a "$CRON_JOB_LOG"
# ) &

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

# # -------------------------------
# # Parallel Job 6: SSL Certificate Installation (measuring execution time and logging to file)
# # -------------------------------
# echo "SSL certification installation..."
# SSL_LOG="/home/azureuser/ssl_certificate.txt"
# (
#     START_TIME=$(date +%s)
#     sudo -u azureuser /home/azureuser/scripts/ssl_certificate_script.sh 2>&1 | tee -a "$SSL_LOG"
#     END_TIME=$(date +%s)
#     ELAPSED_TIME=$((END_TIME - START_TIME))
#     echo "SSL certificate installation completed in $ELAPSED_TIME seconds. Log: $SSL_LOG" | tee -a "$SSL_LOG"
# ) &

# # -------------------------------
# # Parallel Job 7: One-time Restore and Ingest Cron Job
# # -------------------------------
# echo "Setting up one-time cron job for Restore + Ingest..."
# RESTORE_CRON_LOG="/home/azureuser/restore_and_ingest_cron_setup.txt"
# (
#     START_TIME=$(date +%s)
#     sudo -u azureuser bash /home/azureuser/scripts/restore_and_ingest_cron_job.sh 2>&1 | tee -a "$RESTORE_CRON_LOG"
#     END_TIME=$(date +%s)
#     ELAPSED_TIME=$((END_TIME - START_TIME))
#     echo "Restore & Ingest cron job setup completed in $ELAPSED_TIME seconds. Log: $RESTORE_CRON_LOG" | tee -a "$RESTORE_CRON_LOG"
# ) &

# -------------------------------
# Parallel Job 8: One-time Graph Database Ingestion Cron Job
# -------------------------------
echo "Setting up one-time cron job for Graph Database Ingestion..."
GRAPH_CRON_LOG="/home/azureuser/graph_database_cron_setup.txt"
# (
START_TIME=$(date +%s)
sudo -u azureuser bash /home/azureuser/scripts/graph_database_cron_job.sh 2>&1 | tee -a "$GRAPH_CRON_LOG"
END_TIME=$(date +%s)
ELAPSED_TIME=$((END_TIME - START_TIME))
echo "Graph database cron job setup completed in $ELAPSED_TIME seconds. Log: $GRAPH_CRON_LOG" | tee -a "$GRAPH_CRON_LOG"
# ) &

# -------------------------------
# Parallel Job 9: One-time Vector Database Migration Cron Job
# -------------------------------
echo "Setting up one-time cron job for Vector Database Migration..."
VECTOR_CRON_LOG="/home/azureuser/vector_database_cron_setup.txt"
# (
START_TIME=$(date +%s)
sudo -u azureuser bash /home/azureuser/scripts/vector_database_cron_job.sh 2>&1 | tee -a "$VECTOR_CRON_LOG"
END_TIME=$(date +%s)
ELAPSED_TIME=$((END_TIME - START_TIME))
echo "Vector database cron job setup completed in $ELAPSED_TIME seconds. Log: $VECTOR_CRON_LOG" | tee -a "$VECTOR_CRON_LOG"
# ) &

# # 🕒 Wait for all background jobs to complete
# wait
# echo "✅ All parallel jobs completed."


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



