# #!/bin/bash
# set -euo pipefail

# # ✅ Move to a writable directory
# cd /home/azureuser

# # ✅ Ensure virtual environment is activated (optional)
# source /home/azureuser/.venv/bin/activate

# # ✅ Log and run each Python file using the correct interpreter
# echo "Executing update_config.py..."
# sudo -u azureuser python3 /home/azureuser/scripts/update_config.py

# echo "Executing usertextdb_creation.py..."
# sudo -u azureuser python3 /home/azureuser/scripts/usertextdb_creation.py

# echo "✅ All Python scripts executed successfully."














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
