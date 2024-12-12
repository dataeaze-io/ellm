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


# Write TOML formatted content to the file

echo "dns_name = \"$dns_name\"" >> "$CONFIG_FILE"
echo "email_id = \"$email_id\"" >> "$CONFIG_FILE"
echo "openaiEndpoint = \"$openaiEndpoint\"" >> "$CONFIG_FILE"
echo "openaiKey = \"$openaiKey\"" >> "$CONFIG_FILE"
echo "azureSearchEndpoint = \"$azureSearchEndpoint\"" >> "$CONFIG_FILE"
echo "azureSearchKey = \"$azureSearchKey\"" >> "$CONFIG_FILE"
echo "postgresHost = \"$postgresHost\"" >> "$CONFIG_FILE"
echo "client_id = \"$client_id\"" >> "$CONFIG_FILE"
echo "clinet_secret_key = \"$clinet_secret_key\"" >> "$CONFIG_FILE"
echo "tenant_id = \"$tenant_id\"" >> "$CONFIG_FILE"


complieaze_installation_SAS_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/complieaze_installation.zip?sp=r&st=2024-11-25T15:02:04Z&se=2025-01-31T23:02:04Z&spr=https&sv=2022-11-02&sr=b&sig=8WS3%2BURPMHpj0XQ9rz5AnS7D9b%2Bn4CctHTNufTVerqE%3D"
exe_SAS_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/exe.zip?sp=r&st=2024-11-25T15:02:42Z&se=2025-01-31T23:02:42Z&spr=https&sv=2022-11-02&sr=b&sig=mhqG4AdhEEhCpcwsi2Zgm43kY5Y3n4nirBnEI0DmW8I%3D"

echo "Downloading... complieaze_installation files"
# # Download image using wget or curl
wget -O "/home/azureuser/complieaze_installation.zip" $complieaze_installation_SAS_URL

echo "Downloading... exe"
wget -O "/home/azureuser/exe.zip" $exe_SAS_URL

unzip complieaze_installation.zip
unzip exe.zip
rm -r complieaze_installation.zip
rm -r exe.zip

mv complieaze_installation/* ./
mv exe/* ./

rm -r complieaze_installation
rm -r exe

echo "installing neo4j...."
sudo ./scripts/install_neo4j.sh


echo "installing conda..."
./scripts/install_conda.sh

echo "running python files..."
./scripts/run_python_file.sh

echo "ssl certification installation..."
./scripts/ssl_certificate_script.sh

echo "Chrome setup..."
./scripts/install_chrome.sh

echo "Update databases..."
sudo ./scripts/database_update.sh

echo "Running complieaze-webapp"
sudo ./scripts/setup_complieaze_service.sh

echo "setting cron job for pipeline"
sudo ./scripts/cron_job_setup.sh








