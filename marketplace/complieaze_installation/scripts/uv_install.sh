#!/usr/bin/env bash
set -euo pipefail

USERNAME="azureuser"
USER_HOME="/home/${USERNAME}"
VENV_PATH="${USER_HOME}/.venv"

# 1) Install base packages
echo "🔧 Installing base Python and dev tools..."
sudo apt-get update -y
sudo apt-get install -y \
    python3 \
    python3-venv \
    python3-pip \
    build-essential \
    curl

# 2) Ensure `python` points to python3
if ! command -v python >/dev/null 2>&1; then
  echo "🔗 Creating symlink: python -> python3"
  sudo ln -s /usr/bin/python3 /usr/bin/python
fi

# 3) Install uv CLI as azureuser if not already present
if ! sudo -u "$USERNAME" bash -c 'command -v uv >/dev/null 2>&1'; then
  echo "⬇️ Installing uv CLI into ${USER_HOME}/.local/bin..."
  sudo -u "$USERNAME" HOME="$USER_HOME" curl -LsSf https://astral.sh/uv/install.sh | sudo -u "$USERNAME" HOME="$USER_HOME" sh
else
  echo "✅ uv is already installed in ${USER_HOME}"
fi

# 4) Ensure ~/.local/bin is in PATH for azureuser's bashrc
echo "🔧 Ensuring ~/.local/bin is in PATH in ${USER_HOME}/.bashrc..."
sudo -u "$USERNAME" bash -c "
  if ! grep -Fxq 'export PATH=\"\$HOME/.local/bin:\$PATH\"' ${USER_HOME}/.bashrc; then
    echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ${USER_HOME}/.bashrc
    echo '✅ Added ~/.local/bin to PATH in .bashrc'
  else
    echo '✅ PATH already configured in .bashrc'
  fi
"

# 5) Create virtual environment if it doesn't exist
if [ ! -d "$VENV_PATH" ]; then
  echo "🐍 Creating Python virtual environment at $VENV_PATH..."
  sudo -u "$USERNAME" python3 -m venv "$VENV_PATH"
  echo "✅ Virtual environment created."
else
  echo "✅ Virtual environment already exists."
fi


# 6) Explicitly set project path
PROJECT_PATH="${USER_HOME}/scripts"
PYPROJECT_FILE="${PROJECT_PATH}/pyproject.toml"

if [ ! -f "$PYPROJECT_FILE" ]; then
  echo "❌ ERROR: pyproject.toml not found in $PROJECT_PATH"
  exit 1
fi

echo "📁 Found pyproject.toml in: $PROJECT_PATH"


# 7) Install project dependencies using uv
echo "📦 Installing dependencies using uv and pyproject.toml..."
sudo -u "$USERNAME" bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  source $VENV_PATH/bin/activate
  cd $PROJECT_PATH
  uv pip install --break-system-packages --upgrade pip
  uv pip install --break-system-packages hatch
  uv pip install --break-system-packages .
"

echo "✅ Python, virtualenv, uv, and all project dependencies are fully set up."
