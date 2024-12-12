#!/bin/bash

# Define paths
CONDA_PATH="/home/azureuser/miniconda3/bin/conda"
PYTHON_PATH="/home/azureuser/miniconda3/envs/bot/bin/python"

# Activate Conda environment
echo "Activating Conda environment: bot..."

$CONDA_PATH init

source /home/azureuser/.bashrc
source $($CONDA_PATH info --base)/etc/profile.d/conda.sh


$CONDA_PATH activate bot

# Run Python scripts
echo "Executing update_config.py..."
sudo $PYTHON_PATH /home/azureuser/scripts/update_config.py

echo "Executing usertextdb_creation.py..."
sudo $PYTHON_PATH /home/azureuser/scripts/usertextdb_creation.py

echo "All scripts executed successfully in Conda environment: bot."
