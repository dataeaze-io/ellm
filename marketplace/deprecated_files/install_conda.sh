#!/bin/bash

# Exit on any error
set -e
# Enable debugging output
set -x

# Change ownership and permissions for azureuser
sudo chown -R azureuser:azureuser /home/azureuser
sudo chmod -R u+rwx /home/azureuser

# Check if the .conda directory exists; if not, create it
if [ ! -d "/home/azureuser/.conda" ]; then
    echo "Creating missing .conda directory."
    mkdir -p /home/azureuser/.conda
fi

# Ensure correct permissions for Conda config files
sudo chown -R azureuser:azureuser /home/azureuser/.conda
sudo chmod -R u+rwx /home/azureuser/.conda

# Ensure proper permissions for custom script download directory
sudo chmod -R 777 /var/lib/waagent/custom-script/download/0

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

# Download and install Miniconda
mkdir -p $CONDA_DIR
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh -O $INSTALLER
bash $INSTALLER -b -u -p $CONDA_DIR
rm $INSTALLER

# Add Conda to PATH for the current session
export PATH="$CONDA_DIR/bin:$PATH"

# Source Conda initialization script for the current shell session
source $CONDA_DIR/etc/profile.d/conda.sh

# Initialize Conda for the shell session (this configures Conda for the user)
conda init bash || echo "Skipping shell initialization errors."

# Create Conda environment
conda create -n $ENV_NAME python=3.11.5 -y || {
    echo "Failed to create Conda environment $ENV_NAME. Check logs.";
    exit 1;
}

# Check for environment.yml and update environment
if [ -f $ENV_FILE ]; then
    echo "Found environment.yml. Updating environment..."
    conda env update -n $ENV_NAME -f $ENV_FILE || {
        echo "Failed to update Conda environment using $ENV_FILE.";
        exit 1;
    }
else
    echo "No environment.yml file found. Skipping environment update."
fi


# ✅ Move to user home to avoid permission issues from waagent directory
cd /home/azureuser



# Install additional Python packages independently
conda run -n $ENV_NAME $PIP_BIN install langchain==0.2.6 || {
    echo "Failed to install langchain.";
}

conda run -n $ENV_NAME $PIP_BIN install langchain-community==0.2.6 || {
    echo "Failed to install langchain-community.";
}

conda run -n $ENV_NAME $PIP_BIN install langchain-core==0.2.10 || {
    echo "Failed to install langchain-core.";
}

conda run -n $ENV_NAME $PIP_BIN install langchain-openai==0.0.5 || {
    echo "Failed to install langchain-openai.";
}

echo "Miniconda installation completed successfully."

conda install -c conda-forge mamba -y
eval "$(mamba shell hook --shell bash)"  # Adjust shell type if you're using a different shell
mamba activate bot
pip list















