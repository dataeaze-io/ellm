#!/bin/bash
set -euo pipefail

# Get the directory of this script and load settings.conf
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${SCRIPT_DIR}/settings.conf"

if [[ -f "$CONFIG_FILE" ]]; then
    source "$CONFIG_FILE"
    echo "✅ Loaded settings from $CONFIG_FILE"
else
    echo "❌ settings.conf not found in $SCRIPT_DIR"
    exit 1
fi

# Update and install required packages
sudo apt-get update
sudo apt-get install -y certbot python3-certbot-apache

# Set email address and extract the domain name from the config.toml file
EMAIL_ADDRESS=$(grep 'emailID' "$CFG_PATH" | cut -d '=' -f2 | tr -d '[:space:]' | tr -d '"')
DOMAIN_NAME=$(grep 'dnsName' "$CFG_PATH" | cut -d '=' -f2 | tr -d '[:space:]' | tr -d '"')

# Check if certbot is installed
if ! command -v certbot &> /dev/null; then
  echo "Certbot not installed. Installing it now..."
  sudo apt update && sudo apt install -y certbot python3-certbot-apache
fi

# Check if a certificate already exists
if sudo certbot certificates --domain "$DOMAIN_NAME" &> /dev/null; then
  echo "A certificate for $DOMAIN_NAME already exists. Skipping certificate creation."
else
  # Run certbot in non-interactive mode
  sudo certbot --apache \
    --non-interactive \
    --agree-tos \
    --email "$EMAIL_ADDRESS" \
    --domains "$DOMAIN_NAME"
fi

# Path to Apache HTTP and HTTPS configuration files
HTTP_CONF="/etc/apache2/sites-available/000-default.conf"
SSL_CONF="/etc/apache2/sites-available/default-ssl.conf"

# Update HTTP (port 80) configuration
if ! grep -q "ProxyPreserveHost On" "$HTTP_CONF"; then
  echo "Updating $HTTP_CONF with proxy settings..."
  
  sudo sed -i '/DocumentRoot \/var\/www\/html/a \
        ProxyPreserveHost On\n        ProxyPass / http://127.0.0.1:5000/\n        ProxyPassReverse / http://127.0.0.1:5000/' "$HTTP_CONF"
else
  echo "Proxy settings already exist in $HTTP_CONF."
fi

# Update HTTPS (port 443) configuration
if ! grep -q "ProxyPreserveHost On" "$SSL_CONF"; then
  echo "Updating $SSL_CONF with proxy settings..."
  
  sudo sed -i '/DocumentRoot \/var\/www\/html/a \
        ProxyPreserveHost On\n        ProxyPass / http://127.0.0.1:5000/\n        ProxyPassReverse / http://127.0.0.1:5000/' "$SSL_CONF"
else
  echo "Proxy settings already exist in $SSL_CONF."
fi

# Enable necessary Apache modules if they are not already enabled
sudo a2enmod proxy
sudo a2enmod proxy_http
sudo a2enmod ssl

# Enable the site configurations
sudo a2ensite 000-default.conf
sudo a2ensite default-ssl.conf

# Restart Apache to apply changes
sudo systemctl restart apache2

# Configure firewall rules
echo "Configuring firewall rules..."
sudo ufw allow 80     # Allow HTTP traffic
sudo ufw allow 443    # Allow HTTPS traffic
sudo ufw deny 5000    # Deny external access to port 5000

# Restart UFW to apply rules
sudo ufw reload

# Output confirmation
echo "Firewall rules updated: HTTP (80) and HTTPS (443) allowed, port 5000 denied."
echo "Apache2 restarted successfully."
echo "SSL setup and configuration complete."
