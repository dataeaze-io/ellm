#!/bin/bash
set -euo pipefail

USERNAME="azureuser"
USER_HOME="/home/${USERNAME}"
PROJECT_PATH="${USER_HOME}/scripts"
VENV_PATH="${PROJECT_PATH}/.venv"
VENV_PYTHON="${VENV_PATH}/bin/python"

# Check if Python binary exists
if [ ! -x "$VENV_PYTHON" ]; then
  echo "❌ Python binary not found in virtual environment at $VENV_PYTHON"
  exit 1
fi

echo "✅ Using Python from: $VENV_PYTHON"

echo "Executing update_config.py..."
"$VENV_PYTHON" "$PROJECT_PATH/update_config.py"

echo "Executing usertextdb_creation.py..."
"$VENV_PYTHON" "$PROJECT_PATH/usertextdb_creation.py"

echo "✅ All Python scripts executed successfully."