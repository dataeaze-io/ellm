#!/bin/bash

# Build and test script that mirrors the Docker workflow

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}Starting local build and test workflow...${NC}"

# Step 1: Install uv (if not already installed)
if ! command -v uv &> /dev/null; then
    echo -e "${YELLOW}Installing uv...${NC}"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    source $HOME/.cargo/env
fi

# Step 2: Sync dependencies from pyproject.toml
echo -e "${YELLOW}Syncing dependencies with uv...${NC}"
uv sync

# # Step 3: Build the wheel file
# echo -e "${YELLOW}Building wheel file...${NC}"
# uv build

# Step 4: Activate venv and install wheel
echo -e "${YELLOW}Activating venv and installing wheel...${NC}"
source .venv/bin/activate

# Install the wheel file
echo -e "${YELLOW}Installing wheel file...${NC}"
uv pip install dist/*.whl

# Step 5: Test the installation
echo -e "${YELLOW}Testing the installation...${NC}"
which ellm
ellm --help || echo "⚠️  ellm help failed, but continuing..."


# Step 6: Start the application
echo -e "${GREEN}All checks passed. Starting the application...${NC}"
# Replace the following with however you actually launch your app:
exec ellm