
#!/bin/bash
set -euo pipefail

# =========================================================
# Script: incremental_data_ingestion.sh
# Purpose: Run data ingestion for a given regulator.
# Usage: ./incremental_data_ingestion.sh <regulator_name> <config_file>
# =========================================================

if [[ $# -ne 2 ]]; then
    echo "❌ Usage: $0 <regulator_name> <config_file>"
    exit 1
fi

REGULATOR="$1"
CONFIG_FILE="$2"

# ==============================
# Load Global Configuration
# ==============================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE_PATH="$SCRIPT_DIR/settings.conf"

if [[ ! -f "$CONFIG_FILE_PATH" ]]; then
    echo "❌ Error: Configuration file '$CONFIG_FILE_PATH' not found!"
    echo "💡 Please ensure settings.conf exists in the same directory as this script."
    exit 1
fi

# Source all environment variables from settings.conf
source "$CONFIG_FILE_PATH"

# ==============================
# Resolve Paths from settings.conf
# ==============================
if [[ -z "${AZURE_HOME:-}" || -z "${SCRIPTS_PATH:-}" || -z "${VENV_PATH:-}" || -z "${LOG_DIR:-}" ]]; then
    echo "❌ Error: One or more required variables (AZURE_HOME, SCRIPTS_PATH, VENV_PATH, LOG_DIR) are missing in settings.conf"
    exit 1
fi

# ==============================
# Prepare Log File
# ==============================
LOG_DIR="$AZURE_HOME/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/${REGULATOR,,}_pipeline_$(date +%Y%m%d).log"

# ==============================
# Activate Virtual Environment and Execute
# ==============================
export PATH="$AZURE_HOME/.local/bin:$PATH"
cd "$SCRIPTS_PATH" || exit 1
source "$VENV_PATH/bin/activate"

echo "🚀 Starting ingestion for regulator: $REGULATOR"
"$VENV_PATH/bin/complieaze_data_ingestion" -c "$CONFIG_FILE" -t pull_and_ingest >> "$LOG_FILE" 2>&1
echo "✅ Completed ingestion for $REGULATOR. Logs: $LOG_FILE"
