
#!/bin/bash
set -euo pipefail

# ==============================
# Global Configuration
# ==============================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTINGS_FILE="${SCRIPT_DIR}/settings.conf"

if [[ ! -f "$SETTINGS_FILE" ]]; then
    echo "❌ Error: settings.conf not found!"
    exit 1
fi

source "$SETTINGS_FILE"

# ==============================
# Functions
# ==============================

extract_tenant_id() {
    if [[ ! -f "$CFG_PATH" ]]; then
        echo "❌ Error: config.toml not found at $CFG_PATH"
        exit 1
    fi

    local tenant
    tenant=$(grep -Ei 'tenantID|tenant_id' "$CFG_PATH" | cut -d '=' -f2 | tr -d ' "' || true)
    if [[ -z "$tenant" ]]; then
        echo "❌ tenantID missing in $CFG_PATH"
        exit 1
    fi

    echo "$tenant"
}

wait_for_neo4j() {
    echo "⏳ Waiting for Neo4j to become fully operational..."
    for _ in $(seq 1 "$NEO4J_STARTUP_TIMEOUT"); do
        if curl -s "$NEO4J_NATIVE_URL" > /dev/null; then
            echo "✅ Neo4j is ready for password reset."
            return 0
        fi
        sleep "$NEO4J_STARTUP_INTERVAL"
    done
    echo "❌ Neo4j did not start in time."
    exit 1
}

change_password() {
    local tenant_id="$1"
    echo "🔐 Changing Neo4j default password..."
    if "$CYPHER_SHELL_SCRIPT" -u neo4j -p "$NEO4J_DEFAULT_PASSWORD" --database=system \
        "ALTER CURRENT USER SET PASSWORD FROM '$NEO4J_DEFAULT_PASSWORD' TO '$tenant_id';"; then
        echo "✅ Password changed successfully to: $tenant_id"
    else
        echo "❌ Failed to change password."
        exit 1
    fi
}

# ==============================
# Main Execution
# ==============================

TENANT_ID=$(extract_tenant_id)
echo "🔐 tenantID (to be used as new Neo4j password): $TENANT_ID"

wait_for_neo4j
change_password "$TENANT_ID"

echo "🎉 Password reset process completed successfully!"
