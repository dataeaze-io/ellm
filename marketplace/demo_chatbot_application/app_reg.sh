#!/bin/bash

# Install Azure CLI
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Log in to Azure (assuming Managed Identity or pre-configured credentials)
# az login --identity    # Use this if VM has managed identity
# or replace with a service principal login if needed

# Variables
appName="testappreg"
redirectUri="http://localhost:5000"
outputFile="/home/user/Dataeaze/DataSci/Enterprise_llm/marketplace_offer/chatbot_application/config.toml"

# Create app registration
appId=$(az ad app create --display-name $appName --reply-urls $redirectUri --query appId -o tsv)
clientSecret=$(az ad app credential reset --id $appId --query password -o tsv)

# Output config to config.toml
sudo bash -c "cat > $outputFile" <<EOL
client_id = "$appId"
client_secret = "$clientSecret"
redirect_uri = "$redirectUri"
EOL

echo "App registration and config file created successfully."
