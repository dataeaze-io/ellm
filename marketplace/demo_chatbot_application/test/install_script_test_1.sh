#!/bin/bash

# Install necessary packages
sudo apt update -y
sudo apt install postgresql-client -y
sudo apt install unzip -y

# Assign parameters to variables
dns_name=$1
client_id=$2
clinet_secret_key=$3
tenant_id=$4
email_id=$5

CONFIG_FILE="/home/azureuser/config.toml"

# Write TOML formatted content to the file
echo "dns_name = \"$dns_name\"" >> "$CONFIG_FILE"
echo "client_id = \"$client_id\"" >> "$CONFIG_FILE"
echo "clinet_secret_key = \"$clinet_secret_key\"" >> "$CONFIG_FILE"
echo "tenant_id = \"$tenant_id\"" >> "$CONFIG_FILE"
echo "email_id = \"$email_id\"" >> "$CONFIG_FILE"

# Define the SAS URL for the download
complieaze_installation_SAS_URL="https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/complieaze_installation.zip?sp=r&st=2024-11-27T10:00:21Z&se=2025-02-01T18:00:21Z&spr=https&sv=2022-11-02&sr=b&sig=%2BMhrMS7xjpMw2ImlOyyydL7sq5VPDWPojUiMrUoympA%3D"

# Run the wget command as azureuser using su
echo "Downloading... complieaze_installation files"
sudo -u azureuser wget -O /home/azureuser/complieaze_installation.zip $complieaze_installation_SAS_URL

# Unzip the downloaded file as azureuser
echo "Unzipping the downloaded file"
sudo -u azureuser unzip /home/azureuser/complieaze_installation.zip -d /home/azureuser/

# Remove the downloaded zip file as azureuser
echo "Removing the zip file"
sudo -u azureuser rm -r /home/azureuser/complieaze_installation.zip

# Move the unzipped files to the desired location as azureuser
echo "Moving unzipped files"
sudo -u azureuser mv /home/azureuser/complieaze_installation/* /home/azureuser/

# Clean up the extracted directory as azureuser
echo "Cleaning up"
sudo -u azureuser rm -r /home/azureuser/complieaze_installation
