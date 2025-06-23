#!/bin/bash

set -x

echo "🔄 Setting up API Usage Tracking Cron Job..."

# Define paths
TRACK_USAGE_SCRIPT="/home/azureuser/track_usage.sh"
CRON_JOB_FILE="/etc/cron.d/api_usage_tracking"

# ✅ 1️⃣ **Create the API Usage Tracking Script**
cat <<EOF > "$TRACK_USAGE_SCRIPT"
#!/bin/bash
set -x

METERING_API="http://20.36.128.116:5000/report-usage"  # Provider VM API
USAGE_FILE="/home/azureuser/api_usage.json"

# Ensure usage tracking file exists
if [ ! -f "\$USAGE_FILE" ]; then
    echo '{}' > "\$USAGE_FILE"
fi

# Collect necessary details
USER_ID="\$(hostname)"
RESOURCE_ID="\$(curl -s -H Metadata:true 'http://169.254.169.254/metadata/instance/compute/resourceGroupName?api-version=2021-02-01&format=text')"

# Simulate API call tracking (Replace with actual tracking logic)
API_CALLS_USED=\$(jq -r ".\$USER_ID // 0" "\$USAGE_FILE")
API_CALLS_USED=\$((API_CALLS_USED + 50))  # Simulating 50 API calls per cycle

# Update usage tracking file
jq ".\$USER_ID = \$API_CALLS_USED" "\$USAGE_FILE" > "/tmp/api_usage.json" && mv "/tmp/api_usage.json" "\$USAGE_FILE"

# Prepare payload for metering API
PAYLOAD=\$(cat <<PAYLOAD_EOF
{
  "userId": "\$USER_ID",
  "resourceId": "\$RESOURCE_ID",
  "apiCalls": "\$API_CALLS_USED"
}
PAYLOAD_EOF
)

# Send API usage to Provider VM's metering service
echo "📤 Sending API usage data to Metering Service..."
curl -s -X POST "\$METERING_API" \
    -H "Content-Type: application/json" \
    --data "\$PAYLOAD"

echo "✅ API usage tracking data sent successfully!"
EOF

# Make the tracking script executable
chmod +x "$TRACK_USAGE_SCRIPT"

# ✅ 2️⃣ **Schedule Cron Job to Run Every 5 Minutes**
echo "*/5 * * * * root $TRACK_USAGE_SCRIPT" | sudo tee "$CRON_JOB_FILE" > /dev/null

# ✅ 3️⃣ **Ensure the cron job is recognized**
sudo chmod 644 "$CRON_JOB_FILE"
sudo systemctl restart cron

echo "✅ API Usage Tracking Cron Job Installed and Running Every 5 Minutes!"
