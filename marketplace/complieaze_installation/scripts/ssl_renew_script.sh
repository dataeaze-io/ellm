#!/bin/bash

# Check existing certificates
echo "Checking existing SSL certificates..."
sudo certbot certificates

# Renew existing certificates
echo "Renewing SSL certificates..."
sudo certbot renew

# Set email address and domain name
EMAIL_ADDRESS=$(grep 'email_id' /home/azureuser/config.toml | cut -d '=' -f2 | tr -d '[:space:]' | tr -d '"')
DOMAIN_NAME=$(grep 'dns_name' /home/azureuser/config.toml | cut -d '=' -f2 | tr -d '[:space:]' | tr -d '"')

# Reissue or apply SSL certificates for the specified domain
echo "Applying SSL certificate for domain: $DOMAIN_NAME"
sudo certbot --apache --domains "$DOMAIN_NAME" --non-interactive --agree-tos --email "$EMAIL_ADDRESS"

# Check certificates again after changes
echo "Rechecking SSL certificates..."
sudo certbot certificates

# Output confirmation
echo "Certbot operations complete. SSL certificates have been managed successfully."
