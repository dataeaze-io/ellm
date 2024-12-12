#!/bin/bash

# Define variables
SERVICE_NAME="complieaze-webapp"
EXECUTABLE_PATH="/home/azureuser/complieaze-webapp"
WORKING_DIR="/home/azureuser"
USER_NAME="azureuser"

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
  echo "This script must be run as root. Use 'sudo ./setup_complieaze_service.sh'."
  exit 1
fi

# Step 1: Create systemd service file
SERVICE_FILE="/etc/systemd/system/$SERVICE_NAME.service"

echo "Creating systemd service file: $SERVICE_FILE"

cat <<EOL >$SERVICE_FILE
[Unit]
Description=Complieaze Web Application
After=network.target

[Service]
ExecStart=/usr/bin/sudo $EXECUTABLE_PATH -i 0.0.0.0 -p 5000 -w 4 -t 180
WorkingDirectory=$WORKING_DIR
Restart=always
User=$USER_NAME
Environment="PATH=/home/$USER_NAME/miniconda3/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

[Install]
WantedBy=multi-user.target
EOL

# Step 2: Reload systemd to recognize the new service
echo "Reloading systemd daemon..."
systemctl daemon-reload

# Step 3: Enable the service to start on boot
echo "Enabling $SERVICE_NAME service to start on boot..."
systemctl enable $SERVICE_NAME.service

# Step 4: Start the service
echo "Starting $SERVICE_NAME service..."
systemctl start $SERVICE_NAME.service

# # Step 5: Check service status
# echo "Checking $SERVICE_NAME service status..."
# systemctl status $SERVICE_NAME.service

echo "Setup complete. The $SERVICE_NAME service will start automatically on VM boot."
