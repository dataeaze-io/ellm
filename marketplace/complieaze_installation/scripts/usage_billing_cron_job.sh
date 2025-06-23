# #!/bin/bash

# USAGE_CRON_LOG="/home/azureuser/usage_billing_cron_setup.txt"

# echo "✅ Starting Azure Usage Billing Cron Job Setup..." | tee -a "$USAGE_CRON_LOG"

# # Update and install cron if not already installed
# echo "✅ Updating system packages..." | tee -a "$USAGE_CRON_LOG"
# sudo apt update -y >> "$USAGE_CRON_LOG" 2>&1
# echo "✅ Installing cron if not present..." | tee -a "$USAGE_CRON_LOG"
# sudo apt install -y cron >> "$USAGE_CRON_LOG" 2>&1

# # Ensure cron service is enabled and running
# echo "✅ Enabling and starting cron service..." | tee -a "$USAGE_CRON_LOG"
# sudo systemctl enable cron >> "$USAGE_CRON_LOG" 2>&1
# sudo systemctl start cron >> "$USAGE_CRON_LOG" 2>&1

# # Define the Conda Python execution command
# USAGE_BILLING_COMMAND="cd /home/azureuser/scripts && /home/azureuser/miniconda3/envs/bot/bin/python /home/azureuser/scripts/azure_usage_billing_manager.py >> /home/azureuser/scripts/usage_billing_cron.log 2>&1"

# # Cron job to run at the start of every hour
# USAGE_CRON_JOB="0 * * * * $USAGE_BILLING_COMMAND"

# # Add the cron job if not already present
# echo "✅ Configuring crontab for Azure Usage Billing..." | tee -a "$USAGE_CRON_LOG"
# (crontab -l 2>/dev/null | grep -v "/home/azureuser/scripts/azure_usage_billing_manager.py"; echo "$USAGE_CRON_JOB") | crontab -

# echo "✅ Azure Usage Billing cron job successfully added. It will run every hour and log output to usage_billing_cron.log" | tee -a "$USAGE_CRON_LOG"















# #!/bin/bash

# USAGE_CRON_LOG="/home/azureuser/usage_billing_cron_setup.txt"

# echo "✅ Starting Azure Usage Billing Cron Job Setup..." | tee -a "$USAGE_CRON_LOG"

# # Update and install cron if not already installed
# echo "✅ Updating system packages..." | tee -a "$USAGE_CRON_LOG"
# sudo apt update -y >> "$USAGE_CRON_LOG" 2>&1
# echo "✅ Installing cron if not present..." | tee -a "$USAGE_CRON_LOG"
# sudo apt install -y cron >> "$USAGE_CRON_LOG" 2>&1

# # Ensure cron service is enabled and running
# echo "✅ Enabling and starting cron service..." | tee -a "$USAGE_CRON_LOG"
# sudo systemctl enable cron >> "$USAGE_CRON_LOG" 2>&1
# sudo systemctl start cron >> "$USAGE_CRON_LOG" 2>&1

# # Define the cron job line
# USAGE_CRON_JOB="0 * * * * cd /home/azureuser/scripts && /home/azureuser/miniconda3/envs/bot/bin/python /home/azureuser/scripts/azure_usage_billing_manager.py >> /home/azureuser/scripts/usage_billing_cron.log 2>&1"

# # Remove old cron job if exists and add the new one
# echo "✅ Configuring crontab for Azure Usage Billing..." | tee -a "$USAGE_CRON_LOG"
# (crontab -l 2>/dev/null | grep -v "/home/azureuser/scripts/azure_usage_billing_manager.py"; echo "$USAGE_CRON_JOB") | crontab -

# echo "✅ Azure Usage Billing cron job successfully added. It will run every hour and log output to usage_billing_cron.log" | tee -a "$USAGE_CRON_LOG"






















#!/bin/bash

echo "✅ Starting Azure Usage Billing Cron Job Setup..."

# Update and install cron if not already installed
echo "✅ Updating system packages..."
# sudo apt update -y
sudo apt-get update -y


echo "✅ Installing cron if not present..."
# sudo apt install -y cron
sudo apt-get install -y cron


# Ensure cron service is enabled and running
echo "✅ Enabling and starting cron service..."
sudo systemctl enable cron
sudo systemctl start cron

# Define the cron job line
USAGE_CRON_JOB="0 * * * * cd /home/azureuser/scripts && /home/azureuser/miniconda3/envs/bot/bin/python /home/azureuser/scripts/azure_usage_billing_manager.py >> /home/azureuser/scripts/usage_billing_cron.log 2>&1"

# Remove old cron job if exists and add the new one
echo "✅ Configuring crontab for Azure Usage Billing..."
(crontab -l 2>/dev/null | grep -v "/home/azureuser/scripts/azure_usage_billing_manager.py"; echo "$USAGE_CRON_JOB") | crontab -

echo "✅ Azure Usage Billing cron job successfully added. It will run every hour and log output to usage_billing_cron.log"
