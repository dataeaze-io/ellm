
#!/bin/bash

# Exit on any error
#set -e
# Enable debugging output
set -x

sudo apt update -y
sudo apt install postgresql-client -y
sudo apt install unzip -y


openaiEndpoint=$1
openaiKey=$2
azureSearchEndpoint=$3
azureSearchKey=$4
postgresHost=$5
dns_name=$6
client_id=$7
clinet_secret_key=$8
tenant_id=$9
email_id=${10}


# Check if required values are passed
if [[ -z "$openaiEndpoint" || -z "$openaiKey" || -z "$azureSearchEndpoint" || -z "$azureSearchKey" || -z "$postgresHost" || -z "$dns_name" || -z "$client_id" || -z "$clinet_secret_key" || -z "$tenant_id" || -z "$email_id" ]]; then
    echo "Error: One or more required parameters are missing. Exiting installation."
    echo "Parameters received:"
    echo "openaiEndpoint: $openaiEndpoint"
    echo "openaiKey: $openaiKey"
    echo "azureSearchEndpoint: $azureSearchEndpoint"
    echo "azureSearchKey: $azureSearchKey"
    echo "postgresHost: $postgresHost"
    echo "dns_name: $dns_name"
    echo "client_id: $client_id"
    echo "clinet_secret_key: $clinet_secret_key"
    echo "tenant_id: $tenant_id"
    echo "email_id: $email_id"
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
echo "clinet_secret_key = \"$clinet_secret_key\"" >> "$CONFIG_FILE"
echo "tenant_id = \"$tenant_id\"" >> "$CONFIG_FILE"
echo "email_id = \"$email_id\"" >> "$CONFIG_FILE"


complieaze_installation_SAS_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/complieaze_installation.zip?sp=r&st=2025-01-10T12:40:34Z&se=2025-12-30T20:40:34Z&spr=https&sv=2022-11-02&sr=b&sig=Q9XSUhN4Kb0HuuMHHssa8p7y9o5swkpNhmAvmh9ntvo%3D"
exe_SAS_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/exe.zip?sp=r&st=2025-01-10T12:31:51Z&se=2025-12-30T20:31:51Z&spr=https&sv=2022-11-02&sr=b&sig=IYHA9mnVqf%2FwHJxVRO%2BYuYLog689AW5EqU9lGiOYDgY%3D"


echo "Downloading... complieaze_installation files"
sudo -u azureuser wget -O "/home/azureuser/complieaze_installation.zip" $complieaze_installation_SAS_URL

echo "Downloading... exe"
sudo -u azureuser wget -O "/home/azureuser/exe.zip" $exe_SAS_URL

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

# Conda installation
echo "Installing Conda..."
CONDA_LOG="/home/azureuser/conda_install.txt"
sudo -u azureuser bash /home/azureuser/scripts/install_conda.sh 2>&1 | tee -a "$CONDA_LOG"
echo "Conda installation - done. Log: $CONDA_LOG"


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

# Database update
echo "Updating databases..."
DB_UPDATE_LOG="/home/azureuser/database_update.txt"
sudo bash /home/azureuser/scripts/database_update.sh 2>&1 | tee -a "$DB_UPDATE_LOG"
echo "Database update - done. Log: $DB_UPDATE_LOG"

# Running Complieaze Webapp
echo "Running Complieaze webapp..."
COMPLIEAZE_LOG="/home/azureuser/complieaze_service.txt"
sudo bash /home/azureuser/scripts/setup_complieaze_service.sh 2>&1 | tee -a "$COMPLIEAZE_LOG"
echo "Complieaze service - done. Log: $COMPLIEAZE_LOG"

# Setting up cron job for the pipeline
echo "Setting up cron job for the pipeline..."
CRON_JOB_LOG="/home/azureuser/cron_job_setup.txt"
sudo bash /home/azureuser/scripts/cron_job_setup.sh 2>&1 | tee -a "$CRON_JOB_LOG"
echo "Cron job - done. Log: $CRON_JOB_LOG"




# SSL renew script
echo "Setting up cron job for the pipeline..."
CRON_JOB_LOG="/home/azureuser/ssl_renew.txt"
sudo bash /home/azureuser/scripts/ssl_renew_script.sh 2>&1 | tee -a "$SSL_RENEW_LOG"
echo "Cron job - done. Log: $SSL_RENEW_LOG"






