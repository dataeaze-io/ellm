#!/bin/bash

# Step 1: Install necessary packages
echo "Installing required packages..."
# sudo apt update
# sudo apt install -y cron

sudo apt-get update
sudo apt-get install -y cron


# Enable and start cron service
sudo systemctl enable cron
sudo systemctl start cron

# Step 2: Define the cron job commands
RBI_COMMAND="cd /home/azureuser && sudo /home/azureuser/datapipelineexe -c \"/home/azureuser/config/rbi_data_ingestion_config.toml\" -t \"pull_and_ingest\""
SEBI_COMMAND="cd /home/azureuser && sudo /home/azureuser/datapipelineexe -c \"/home/azureuser/config/sebi_data_ingestion_config.toml\" -t \"pull_and_ingest\""

RBI_CRON_JOB="0 13 * * * $RBI_COMMAND"
SEBI_CRON_JOB="0 15 * * * $SEBI_COMMAND"

# Step 3: Add the cron jobs to the crontab
echo "Adding the cron jobs..."
(crontab -l 2>/dev/null; echo "$RBI_CRON_JOB") | crontab -
(crontab -l 2>/dev/null; echo "$SEBI_CRON_JOB") | crontab -

# Step 4: Verify the cron jobs were added
echo "Verifying the cron jobs..."
crontab -l | grep -q "$RBI_COMMAND" && echo "RBI cron job added successfully!" || echo "Failed to add RBI cron job."
crontab -l | grep -q "$SEBI_COMMAND" && echo "SEBI cron job added successfully!" || echo "Failed to add SEBI cron job."

# Step 5: Provide feedback to the user
echo "Setup complete. The RBI cron job will run every day at 1 PM, and the SEBI cron job will run every day at 3 PM."
