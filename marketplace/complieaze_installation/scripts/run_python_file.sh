#!/bin/bash
set -euo pipefail

VENV_PATH="/home/azureuser/.venv"
VENV_PYTHON="${VENV_PATH}/bin/python"

# ✅ Use virtualenv Python directly (don't use system python)
echo "Executing update_config.py..."
"$VENV_PYTHON" /home/azureuser/scripts/update_config.py

echo "Executing usertextdb_creation.py..."
"$VENV_PYTHON" /home/azureuser/scripts/usertextdb_creation.py

echo "✅ All Python scripts executed successfully."
