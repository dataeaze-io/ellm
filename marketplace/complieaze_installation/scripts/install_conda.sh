#!/bin/bash

# Exit on any error
set -e
# Enable debugging output
set -x

# Define variables
USER_HOME="/home/azureuser"
CONDA_DIR="$USER_HOME/miniconda3"
CONDA_BIN="$CONDA_DIR/bin/conda"
PIP_BIN="$CONDA_DIR/bin/pip"
INSTALLER="$CONDA_DIR/miniconda.sh"
ENV_NAME="bot"
ENV_FILE="$USER_HOME/environment.yml"
LOG_FILE="$USER_HOME/conda_install.log"

# Start logging
exec > >(tee -a $LOG_FILE) 2>&1

# Create a directory for Miniconda
mkdir -p $CONDA_DIR

# Download the Miniconda installer script
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh -O $INSTALLER

# Install Miniconda silently (-b for batch mode, -u to update, -p to specify installation path)
bash $INSTALLER -b -u -p $CONDA_DIR

# Remove the installer script
rm $INSTALLER

# Add Conda to PATH explicitly for this script
export PATH="$CONDA_DIR/bin:$PATH"

# Ensure Conda is initialized for non-interactive shells
$CONDA_BIN init --all || echo "Conda initialization skipped for some shells."

# Reload shell configuration to apply changes
source $USER_HOME/.bashrc || echo "Sourcing .bashrc failed."

# Create the Conda environment
$CONDA_BIN create -n $ENV_NAME python=3.8 -y || {
    echo "Failed to create Conda environment $ENV_NAME. Check logs.";
    exit 1;
}

# Check if environment.yml exists and update the environment
if [ -f $ENV_FILE ]; then
    echo "Found environment.yml. Updating environment..."
    $CONDA_BIN env update -n $ENV_NAME -f $ENV_FILE || {
        echo "Failed to update Conda environment using $ENV_FILE.";
        exit 1;
    }
else
    echo "No environment.yml file found at $ENV_FILE. Skipping environment update."
fi

# Install additional Python packages using pip
$CONDA_BIN run -n $ENV_NAME $PIP_BIN install langchain==0.2.7 || echo "Failed to install langchain."
$CONDA_BIN run -n $ENV_NAME $PIP_BIN install langchain-community==0.2.6 || echo "Failed to install langchain-community."
$CONDA_BIN run -n $ENV_NAME $PIP_BIN install langchain-core==0.2.10 || echo "Failed to install langchain-core."
$CONDA_BIN run -n $ENV_NAME $PIP_BIN install langchain-openai==0.0.5 || echo "Failed to install langchain-openai."

# Print confirmation message
echo "Miniconda installation completed, and the '$ENV_NAME' environment has been created with the specified packages."

# Log success message to a file
echo "Script completed successfully at $(date)"
