#!/bin/bash

# Update and install required packages
sudo apt update
sudo apt install -y certbot python3-certbot-apache expect

# Set email address and extract the domain name from config.toml file
EMAIL_ADDRESS=$(grep 'email_id' /home/azureuser/config.toml | cut -d '=' -f2 | tr -d '[:space:]' | tr -d '"')
DOMAIN_NAME=$(grep 'dns_name' /home/azureuser/config.toml | cut -d '=' -f2 | tr -d '[:space:]' | tr -d '"')

# Run certbot with expect to handle interactive prompts
expect << EOF
  spawn sudo certbot --apache
  
  expect "Enter email address"
  send "$EMAIL_ADDRESS\r"
  
  expect "Do you agree"
  send "Agree\r"
  
  expect "Would you be willing"
  send "Yes\r"
  
  expect "Please enter the domain name"
  send "$DOMAIN_NAME\r"
  
  expect "Are you sure"
  send "Y\r"
  
  expect "Please choose whether"
  send "\r"
EOF

# Path to the SSL configuration file
SSL_CONF="/etc/apache2/sites-available/000-default-le-ssl.conf"

# Add proxy configurations to the SSL configuration file
if ! grep -q "ProxyPreserveHost On" "$SSL_CONF"; then
  echo "Updating $SSL_CONF with proxy settings..."
  
  # Insert proxy settings just below the DocumentRoot line
  sudo sed -i '/DocumentRoot \/var\/www\/html/a \
        ProxyPreserveHost On\n        ProxyPass / http://127.0.0.1:5000/\n        ProxyPassReverse / http://127.0.0.1:5000/' "$SSL_CONF"
else
  echo "Proxy settings already exist in $SSL_CONF."
fi

sudo a2enmod proxy
sudo a2enmod proxy_http

# Restart Apache2 to apply changes
sudo systemctl restart apache2
echo "Apache2 restarted successfully."

echo "SSL setup and configuration complete."
