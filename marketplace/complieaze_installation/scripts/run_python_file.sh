
#!/bin/bash

# Define the environment name
ENV_NAME=bot

# Source the conda shell script to ensure conda is initialized
source /home/azureuser/miniconda3/etc/profile.d/conda.sh

# Activate the environment using mamba (or conda if you prefer)
eval "$(mamba shell hook --shell bash)"  # Adjust shell type if you're using a different shell
mamba activate $ENV_NAME

# Check and echo the active environment
echo "Activated Conda environment: $(conda info --envs | grep '*' | awk '{print $1}')"

# Define the Python path in the 'bot' environment
PYTHON_PATH="/home/azureuser/miniconda3/envs/bot/bin/python"

# Run Python scripts using the correct Python executable with sudo
echo "Executing update_config.py..."
sudo $PYTHON_PATH /home/azureuser/scripts/update_config.py

echo "Executing usertextdb_creation.py..."
sudo $PYTHON_PATH /home/azureuser/scripts/usertextdb_creation.py

# Print the active environment name dynamically
echo "All scripts executed successfully in Conda environment: $(conda info --envs | grep '*' | awk '{print $1}')"














