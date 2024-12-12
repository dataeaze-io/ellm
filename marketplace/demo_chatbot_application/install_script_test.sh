#!/bin/bash

sudo apt update -y
sudo apt install postgresql-client -y
sudo apt install unzip -y


dns_name=$1
email_id=$2


openaiEndpoint="https://vm-test-only-21-openai.openai.azure.com/"
openaiKey="3c88e3322f6343efa610f07338768945"
azureSearchEndpoint="https://vm-test-only-21-azureai.search.windows.net"
azureSearchKey="dPyz4XXSY8nS8TMeqy0YT0vyKgaRfgJ2IZZ0JrzumRAzSeCHR1DF"
postgresHost="vm-test-postgres.postgres.database.azure.com"
# dns_name=$6
client_id="3f7bb7cd-315c-4837-adf5-ed01b55de4eb"
clinet_secret_key="6-c8Q~cTofpWqETRRGck9vRSrgTPeTYJN2hEEahl"
tenant_id="e4ca7ce8-c04d-4047-b712-020b9ab3fb1c"
# emaid_id=$10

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

complieaze_installation_SAS_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/complieaze_installation.zip?sp=r&st=2024-12-06T11:12:33Z&se=2024-12-06T19:12:33Z&spr=https&sv=2022-11-02&sr=b&sig=LJppebciNZfZKw3n9u%2BR%2B9%2FHzFjT3aUkHHtSAu%2FFlOE%3D"
# exe_SAS_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/exe.zip?sp=r&st=2024-11-25T15:02:42Z&se=2025-01-31T23:02:42Z&spr=https&sv=2022-11-02&sr=b&sig=mhqG4AdhEEhCpcwsi2Zgm43kY5Y3n4nirBnEI0DmW8I%3D"


# echo "Zip file (complieaze installation / exe) - done" >> "$LOG_FILE"

echo "Downloading... complieaze_installation files"
# # Download image using wget or curl
sudo -u azureuser wget -O "/home/azureuser/complieaze_installation.zip" $complieaze_installation_SAS_URL

# echo "Downloading... exe"
# sudo -u azureuser wget -O "/home/azureuser/exe.zip" $exe_SAS_URL

sudo -u azureuser unzip /home/azureuser/complieaze_installation.zip -d /home/azureuser/
# sudo -u azureuser unzip /home/azureuser/exe.zip -d /home/azureuser/
# sudo -u azureuser rm -r /home/azureuser/complieaze_installation.zip 
# sudo -u azureuser rm -r /home/azureuser/exe.zip

sudo -u azureuser mv /home/azureuser/complieaze_installation/* /home/azureuser/
# sudo -u azureuser mv /home/azureuser/exe/*  /home/azureuser/

# sudo -u azureuser rm -r /home/azureuser/complieaze_installation
# sudo -u azureuser rm -r /home/azureuser/exe

echo "installing neo4j...."
sudo bash /home/azureuser/scripts/install_neo4j.sh

# echo "Neo4j - done" >> "$LOG_FILE"


echo "installing conda..."

sudo bash /home/azureuser/scripts/install_conda.sh

# sudo -u azureuser /home/azureuser/scripts/install_conda.sh
# sudo -u azureuser bash -c "
#   export PATH=/home/azureuser/miniconda3/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/snap/bin
#   export XDG_CONFIG_HOME=/home/azureuser/.config
#   mkdir -p \$XDG_CONFIG_HOME/conda
#   chown -R azureuser:azureuser /home/azureuser/.config
#   chown -R azureuser:azureuser /home/azureuser/miniconda3
#   bash /home/azureuser/scripts/install_conda.sh
# "

# 
# echo "Conda installation - done" >> "$LOG_FILE"

# echo "running python files..."
sudo -u azureuser /home/azureuser/scripts/run_python_file.sh


echo "ssl certification installation..."
sudo /home/azureuser/scripts/ssl_certificate_script.sh

# echo "SSL certificate - done" >> "$LOG_FILE"

echo "Chrome setup..."
sudo -u azureuser /home/azureuser/scripts/install_chrome.sh

# echo "Chrome_setup - done" >> "$LOG_FILE"

# echo "Update databases..."
# sudo /home/azureuser/scripts/database_update.sh

# echo "updating database - done" >> "$LOG_FILE"

# echo "Running complieaze-webapp"
# sudo /home/azureuser/scripts/setup_complieaze_service.sh

# echo "Complieaze service - done" >> "$LOG_FILE"

# echo "setting cron job for pipeline"
# sudo /home/azureuser/scripts/cron_job_setup.sh








