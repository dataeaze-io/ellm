#!/bin/bash

set -x

METERING_API="http://20.36.128.116:5000/report-usage"  # Provider VM's Metering API
USAGE_FILE="/home/azureuser/api_usage.json"

# Simulated API call tracking
if [ ! -f "$USAGE_FILE" ]; then
    echo '{}' > "$USAGE_FILE"
fi

USER_ID="$(hostname)"
RESOURCE_ID="$(curl -s -H Metadata:true 'http://169.254.169.254/metadata/instance/compute/resourceGroupName?api-version=2021-02-01&format=text')"

# Increment API call count (replace this with real API tracking logic)
API_CALLS_USED=$(jq -r ".$USER_ID // 0" "$USAGE_FILE")
API_CALLS_USED=$((API_CALLS_USED + 50))  # Simulating 50 API calls

# Update usage file
jq ".$USER_ID = $API_CALLS_USED" "$USAGE_FILE" > "/tmp/api_usage.json" && mv "/tmp/api_usage.json" "$USAGE_FILE"

# Send data to Provider VM's metering service
PAYLOAD=$(cat <<EOF
{
  "userId": "$USER_ID",
  "resourceId": "$RESOURCE_ID",
  "apiCalls": "$API_CALLS_USED"
}
EOF
)

echo "📤 Sending API usage data to Metering Service..."
curl -s -X POST "$METERING_API" \
    -H "Content-Type: application/json" \
    --data "$PAYLOAD"

echo "✅ Usage data sent!"
