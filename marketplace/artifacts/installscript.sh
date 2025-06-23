#!/bin/bash

# Exit on any error
set -e
set -euo pipefail

# Enable debugging output
set -x


# # Update package list and install dependencies using apt-get (script-safe)
# sudo apt-get update -y
# sudo apt-get install -y postgresql-client
# sudo apt-get install -y unzip
# # Following added additional 
# sudo apt-get install -y build-essential gcc g++ python3-dev
# sudo apt-get install -y \
#     python3-full \
#     python3-venv \
#     python3-pip \
#     build-essential \
#     gcc \
#     g++ \
#     unzip \
#     curl



# Update package list
sudo apt-get update -y

# Install dependencies with non-interactive mode
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y postgresql-client
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y unzip
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y build-essential gcc g++ python3-dev

# Install Python-related packages
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3-full \
    python3-venv \
    python3-pip \
    build-essential \
    gcc \
    g++ \
    unzip \
    curl



# Create the 'test' directory at /home/azureuser/
mkdir -p /home/azureuser/testing_landing
mkdir -p /home/azureuser/testing_landing/tmp_dir
mkdir -p /home/azureuser/testing_landing/test_4
mkdir -p /home/azureuser/testing_landing/doc_compare
mkdir -p /home/azureuser/testing_landing/doc_compare/result
mkdir -p /home/azureuser/pdfs

# sudo mkdir -p /home/azureuser/testing_landing/test_4/landing_folder
# sudo chown -R azureuser:azureuser /home/azureuser/testing_landing
# chmod -R 755 /home/azureuser/testing_landing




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
    -z "$referenceChangesEndpoint" || -z "$referenceChangesApiKey" ]]; then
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


# Ensure /var/lib/waagent/custom-script has correct permissions
sudo chown -R azureuser:azureuser /var/lib/waagent/custom-script/
sudo chmod -R u+rwx /var/lib/waagent/custom-script/


# ✅ Also fix permissions for the active download directory to avoid PermissionError in conda run
sudo chown -R azureuser:azureuser /var/lib/waagent/custom-script/download/0
sudo chmod -R u+rwx /var/lib/waagent/custom-script/download/0


# Define storage base details and split SAS token
storing1="enterprisellmstorage"
containering1="isg-deployment-withsewrvice-uv"

# Construct complete blob URLs using split variables
complieaze_installation_toki1="?sp=r&st=2025-06-23T11:01:42Z&se=2026-06-18T19:01:42Z&spr=https&sv=2024-11-04&sr=b&sig=%2FG2xOhfsG6y26TAqawk8rcOOsrYaore46vVPUfI9gO8%3D"
complieaze_installation="https://${storing1}.blob.core.windows.net/${containering1}/complieaze_installation.zip${complieaze_installation_toki1}"

exe_installation_toki2="?sp=r&st=2025-06-19T17:29:16Z&se=2026-06-23T01:29:16Z&spr=https&sv=2024-11-04&sr=b&sig=wNezeiPxWIKyJlNpGerQvt7pplRHTqV414icaopqZ5M%3D"
exe_installation="https://${storing1}.blob.core.windows.net/${containering1}/exe.zip${exe_installation_toki2}"


echo "Downloading... complieaze_installation files"
sudo -u azureuser wget -O "/home/azureuser/complieaze_installation.zip" $complieaze_installation

echo "Downloading... exe"
sudo -u azureuser wget -O "/home/azureuser/exe.zip" $exe_installation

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


# Neo4j installation
echo "Installing Neo4j..."
NEO4J_LOG="/home/azureuser/neo4j_install.txt"
if ! sudo bash /home/azureuser/scripts/install_neo4j.sh 2>&1 | tee -a "$NEO4J_LOG"; then
    echo "Neo4j installation failed. Log: $NEO4J_LOG" | tee -a "$NEO4J_LOG"
    exit 1
fi
echo "Neo4j - done. Log: $NEO4J_LOG"

# # Conda installation
# echo "Installing Conda..."
# CONDA_LOG="/home/azureuser/conda_install.txt"
# sudo -u azureuser bash /home/azureuser/scripts/install_conda.sh 2>&1 | tee -a "$CONDA_LOG"
# echo "Conda installation - done. Log: $CONDA_LOG"


# UV installation
echo "Installing UV..."
UV_LOG="/home/azureuser/uv_install.txt"
sudo -u azureuser bash /home/azureuser/scripts/uv_install.sh 2>&1 | tee -a "$UV_LOG"
echo "UV installation - done. Log: $UV_LOG"


# Running Python files
echo "Running python files..."
PYTHON_LOG="/home/azureuser/run_python_file.txt"
sudo -u azureuser bash /home/azureuser/scripts/run_python_file.sh 2>&1 | tee -a "$PYTHON_LOG"
echo "Python scripts executed. Log: $PYTHON_LOG"


# SSL certification installation
echo "SSL certification installation..."
SSL_LOG="/home/azureuser/ssl_certificate.txt"
sudo -u azureuser /home/azureuser/scripts/ssl_certificate_script.sh 2>&1 | tee -a "$SSL_LOG"
echo "SSL certificate - done. Log: $SSL_LOG"

# Chrome setup
echo "Chrome setup..."
CHROME_LOG="/home/azureuser/chrome_setup.txt"
sudo -u azureuser /home/azureuser/scripts/install_chrome.sh 2>&1 | tee -a "$CHROME_LOG"
echo "Chrome setup - done. Log: $CHROME_LOG"

# # Database update
# echo "Updating databases..."
# DB_UPDATE_LOG="/home/azureuser/database_update.txt"
# sudo bash /home/azureuser/scripts/database_update.sh 2>&1 | tee -a "$DB_UPDATE_LOG"
# echo "Database update - done. Log: $DB_UPDATE_LOG"

# Running Complieaze Webapp
echo "Running Complieaze webapp..."
COMPLIEAZE_LOG="/home/azureuser/complieaze_service.txt"
sudo bash /home/azureuser/scripts/setup_complieaze_service.sh 2>&1 | tee -a "$COMPLIEAZE_LOG"
echo "Complieaze service - done. Log: $COMPLIEAZE_LOG"

# Setting up cron job for the pipeline
echo "Setting up cron job for the pipeline..."
CRON_JOB_LOG="/home/azureuser/cron_job_setup.txt"
sudo bash /home/azureuser/scripts/cron_job_setup.sh 2>&1 | tee -a "$CRON_JOB_LOG"
echo "Pipeline cron job - done. Log: $CRON_JOB_LOG"


# SSL renew script
echo "Setting up cron job for the pipeline..."
SSL_RENEW_LOG="/home/azureuser/ssl_renew.txt"
sudo bash /home/azureuser/scripts/ssl_renew_script.sh 2>&1 | tee -a "$SSL_RENEW_LOG"
echo "SSL renew cron job - done. Log: $SSL_RENEW_LOG"


# Setup cron job for Azure Usage Billing to Marketplace
echo "Setting up cron job for Azure Usage Billing..."
USAGE_CRON_LOG="/home/azureuser/usage_billing_cron_setup.txt"
sudo -u azureuser bash /home/azureuser/scripts/usage_billing_cron_job.sh 2>&1 | tee -a "$USAGE_CRON_LOG"
echo "Usage Billing cron job - done. Log: $USAGE_CRON_LOG"


# SSL renew cron job every 60 days
echo "Setting up cron job for SSL Certificate Renewal..."
SSL_RENEW_CRON_LOG="/home/azureuser/ssl_renew_cron_setup.txt"
sudo -u azureuser bash /home/azureuser/scripts/ssl_renew_certificate_cron_job.sh 2>&1 | tee -a "$SSL_RENEW_CRON_LOG"
echo "SSL renew cron job - done. Log: $SSL_RENEW_CRON_LOG"




