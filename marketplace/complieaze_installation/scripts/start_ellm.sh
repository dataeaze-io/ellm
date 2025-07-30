#!/usr/bin/env bash
set -euo pipefail

# Load settings.conf
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${SCRIPT_DIR}/settings.conf"

if [[ -f "$CONFIG_FILE" ]]; then
    source "$CONFIG_FILE"
    echo "✅ Loaded settings from $CONFIG_FILE"
else
    echo "❌ settings.conf not found in $SCRIPT_DIR"
    exit 1
fi

# ✅ Set HOME explicitly (important for uv and other CLI tools in systemd)
export HOME="${AZURE_HOME}"

# ✅ Activate the virtual environment
source "${VENV_PATH}/bin/activate"

# ✅ Ensure uv is in PATH (installed in ~/.local/bin)
export PATH="${AZURE_HOME}/.local/bin:${PATH}"

# ✅ Use correct .whl path inside scripts/dist
uv pip install --break-system-packages --upgrade "${DIST_DIR}/"*.whl

# ✅ Run the application (installed via the wheel)
exec complieaze_webapp
