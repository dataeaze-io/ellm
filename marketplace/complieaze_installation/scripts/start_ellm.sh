#!/usr/bin/env bash
set -euo pipefail

# ✅ Set HOME explicitly (important for uv and other CLI tools in systemd)
export HOME="/home/azureuser"

# ✅ Activate the virtual environment
source "${HOME}/.venv/bin/activate"

# ✅ Ensure uv is in PATH (installed in ~/.local/bin)
export PATH="${HOME}/.local/bin:${PATH}"

# ✅ Use correct .whl path inside scripts/dist
uv pip install --break-system-packages --upgrade "${HOME}/scripts/dist/"*.whl

# ✅ Run the application (installed via the wheel)
exec complieaze_webapp

