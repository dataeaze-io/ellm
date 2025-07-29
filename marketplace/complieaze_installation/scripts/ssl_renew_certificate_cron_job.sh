#!/bin/bash
set -euo pipefail

# Step 0: Load external configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${SCRIPT_DIR}/settings.conf"

if [[ -f "$CONFIG_FILE" ]]; then
    source "$CONFIG_FILE"
    echo "✅ Loaded settings from $CONFIG_FILE"
else
    echo "❌ settings.conf not found in $SCRIPT_DIR"
    exit 1
fi

# Step 1: Install cron if not already installed
echo "Installing cron if necessary..."
sudo apt-get update
sudo apt-get install -y cron

# Step 2: Ensure the cron service is enabled and running
sudo systemctl enable cron
sudo systemctl start cron

# Step 3: Define the cron job command
SSL_RENEW_COMMAND="bash ${SCRIPTS_PATH}/ssl_renew_script.sh >> ${AZURE_HOME}/ssl_renew_cron.log 2>&1"

# Step 4: Define the cron job schedule (Every 60 days at 2:30 AM)
SSL_RENEW_CRON_JOB="30 2 1 1,3,5,7,9,11 * $SSL_RENEW_COMMAND"

# Step 5: Add the SSL renew cron job if not already present
(crontab -l 2>/dev/null | grep -v "$SSL_RENEW_COMMAND"; echo "$SSL_RENEW_CRON_JOB") | crontab -

echo "✅ SSL certificate renew cron job added. Scheduled to run every 60 days."
