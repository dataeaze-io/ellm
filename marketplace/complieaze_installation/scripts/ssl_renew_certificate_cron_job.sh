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
if ! dpkg -s cron >/dev/null 2>&1; then
    echo "📦 Installing cron..."
    sudo apt-get update
    sudo apt-get install -y cron
else
    echo "✅ Cron is already installed."
fi

# Step 2: Ensure the cron service is enabled and running
echo "🔄 Enabling and starting cron service..."
sudo systemctl enable cron
sudo systemctl start cron


# Consider defining this in settings.conf as SSL_CRON_LOG_FILE
SSL_RENEW_COMMAND="bash $SSL_RENEW_SCRIPT >> $SSL_CRON_LOG_FILE 2>&1"

# Tag for identifying the cron job reliably
CRON_TAG="# SSL_RENEW_CRON_JOB"

# Schedule: 2:30 AM on the 1st of Jan, Mar, May, Jul, Sep, Nov (i.e. every 60 days)
SSL_RENEW_CRON_JOB="30 2 1 1,3,5,7,9,11 * $SSL_RENEW_COMMAND $CRON_TAG"

# Step 4: Create isolated temp directory for cron
# Create the directory and generate a temp file
mkdir -p "$SSL_CRON_TEMP_DIR"
CRON_TEMP=$(mktemp "${SSL_CRON_TEMP_DIR}/${SSL_CRON_TEMP_PATTERN}")

# Step 5: Export existing crontab except old SSL renew jobs
sudo -u "$USERNAME" bash -c "crontab -l 2>/dev/null | grep -v '$CRON_TAG' > '$CRON_TEMP'" || true

# Step 6: Append the new cron job safely
sudo -u "$USERNAME" bash -c "printf '%s\n' '$SSL_RENEW_CRON_JOB' >> '$CRON_TEMP'"

# Step 7: Install the updated crontab
if sudo -u "$USERNAME" crontab "$CRON_TEMP"; then
    echo "✅ SSL certificate renew cron job installed for $USERNAME"
else
    echo "❌ Failed to install SSL cron job"
    rm -f "$CRON_TEMP" 2>/dev/null || true
    exit 1
fi

# Step 8: Clean up temp file safely
rm -f "$CRON_TEMP" 2>/dev/null || true

echo "🕒 Cron job schedule: $SSL_RENEW_CRON_JOB"
echo "✅ Cron job will run every 60 days at 2:30 AM (Jan, Mar, May, Jul, Sep, Nov)"

