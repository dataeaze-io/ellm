#!/bin/bash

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

CONFIG_FILE="/home/azureuser/config.toml"
LOG_FILE="/home/azureuser/log.txt"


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

echo "Config_file - done" >> "$LOG_FILE"

complieaze_installation_SAS_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/complieaze_installation.zip?sp=r&st=2024-11-29T10:07:32Z&se=2025-02-01T18:07:32Z&spr=https&sv=2022-11-02&sr=b&sig=FbgOVdxlAZSG4T%2Bjb0gZkxGfToaxmDazonkLESzJ4pk%3D"
exe_SAS_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/exe.zip?sp=r&st=2024-11-25T15:02:42Z&se=2025-01-31T23:02:42Z&spr=https&sv=2022-11-02&sr=b&sig=mhqG4AdhEEhCpcwsi2Zgm43kY5Y3n4nirBnEI0DmW8I%3D"

echo "Zip file (complieaze installation / exe) - done" >> "$LOG_FILE"

echo "Downloading... complieaze_installation files"
# # Download image using wget or curl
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

echo "installing neo4j...."
sudo bash /home/azureuser/scripts/install_neo4j.sh

echo "Neo4j - done" >> "$LOG_FILE"

echo "installing conda..."
sudo /home/azureuser/scripts/install_conda.sh

echo "Conda installation - done" >> "$LOG_FILE"

echo "running python files..."
sudo -u azureuser /home/azureuser/scripts/run_python_file.sh

echo "ssl certification installation..."
sudo -u azureuser /home/azureuser/scripts/ssl_certificate_script.sh

echo "SSL certificate - done" >> "$LOG_FILE"

echo "Chrome setup..."
sudo -u azureuser /home/azureuser/scripts/install_chrome.sh

echo "Chrome_setup - done" >> "$LOG_FILE"

echo "Update databases..."
sudo /home/azureuser/scripts/database_update.sh

echo "updating database - done" >> "$LOG_FILE"

echo "Running complieaze-webapp"
sudo /home/azureuser/scripts/setup_complieaze_service.sh

echo "Complieaze service - done" >> "$LOG_FILE"

echo "setting cron job for pipeline"
sudo /home/azureuser/scripts/cron_job_setup.sh

echo "Cron job - done" >> "$LOG_FILE"








