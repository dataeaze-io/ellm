#!/bin/bash
set -euo pipefail

# ==============================
# Source Configuration
# ==============================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTINGS_FILE="${SCRIPT_DIR}/settings.conf"

if [[ ! -f "$SETTINGS_FILE" ]]; then
    echo "❌ Error: settings.conf not found!"
    exit 1
fi

source "$SETTINGS_FILE"

# ==============================
# Extract Tenant ID from config
# ==============================
if [[ ! -f "$CFG_PATH" ]]; then
    echo "❌ Error: config.toml not found at $CFG_PATH"
    exit 1
fi

TENANT_ID=$(grep -Ei 'tenantID|tenant_id' "$CFG_PATH" | cut -d '=' -f2 | tr -d ' "' || true)
if [[ -z "$TENANT_ID" ]]; then
    echo "❌ tenantID missing in $CFG_PATH"
    exit 1
fi

echo "🔐 tenantID (to be used as new Neo4j password): $TENANT_ID"

# ==============================
# Wait for Neo4j to Start
# ==============================
echo "🔐 Waiting for Neo4j to become fully operational..."
for i in $(seq 1 "$NEO4J_STARTUP_TIMEOUT"); do
    if curl -s "$NEO4J_NATIVE_URL" > /dev/null; then
        echo "✅ Neo4j is ready for password reset."
        break
    fi
    sleep "$NEO4J_STARTUP_INTERVAL"
done

# ==============================
# Change Default Password
# ==============================
echo "🔐 Changing Neo4j default password..."
if "$CYPHER_SHELL_SCRIPT" -u neo4j -p "$NEO4J_DEFAULT_PASSWORD" --database=system \
    "ALTER CURRENT USER SET PASSWORD FROM '$NEO4J_DEFAULT_PASSWORD' TO '$TENANT_ID';"; then
    echo "✅ Password changed successfully to: $TENANT_ID"
else
    echo "❌ Failed to change password."
    exit 1
fi
