#!/bin/bash

sudo apt-get install ca-certificates curl apt-transport-https lsb-release gnupg
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash


# Define the application name and redirect URI
APP_NAME="MyApp06"
REDIRECT_URI="http://localhost:5000"
SIGN_IN_AUDIENCE="AzureADandPersonalMicrosoftAccount"

# Create the Azure AD application and capture the output
APP_OUTPUT=$(az ad app create --display-name "$APP_NAME" --web-redirect-uris "$REDIRECT_URI" --sign-in-audience "$SIGN_IN_AUDIENCE" --output json)

# Extract the client ID from the output
CLIENT_ID=$(echo "$APP_OUTPUT" | jq -r .appId)
echo "Client ID: $CLIENT_ID"

# Reset the credentials to create a client secret
SECRET_OUTPUT=$(az ad app credential reset --id "$CLIENT_ID" --append --display-name "$APP_NAME" --output json)

# Extract the client secret from the output
CLIENT_SECRET=$(echo "$SECRET_OUTPUT" | jq -r .password)
echo "Client Secret: $CLIENT_SECRET"

# Optionally, save to a TOML file
cat <<EOL > app_credentials.toml
client_id = "$CLIENT_ID"
client_secret = "$CLIENT_SECRET"
EOL

echo "Credentials saved to app_credentials.toml"
