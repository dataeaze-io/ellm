#!/usr/bin/env bash
set -euo pipefail

USERNAME="azureuser"
USER_HOME="/home/${USERNAME}"
PROJECT_PATH="${USER_HOME}/scripts"
DIST_PATH="${PROJECT_PATH}/dist"
PYPROJECT_FILE="${PROJECT_PATH}/pyproject.toml"
WHEEL_FILE="${DIST_PATH}/ellm-0.1.0-py3-none-any.whl"
VENV_PATH="${USER_HOME}/.venv"



# 2) Add PostgreSQL APT repository (if not already added)
PGDG_LIST="/etc/apt/sources.list.d/pgdg.list"
if [ ! -f "$PGDG_LIST" ]; then
  echo "➕ Adding PostgreSQL APT repository..."
  curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc | \
    gpg --dearmor | \
    sudo tee /usr/share/keyrings/postgresql-archive-keyring.gpg > /dev/null

  echo "deb [signed-by=/usr/share/keyrings/postgresql-archive-keyring.gpg] http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" | \
    sudo tee "$PGDG_LIST" > /dev/null

  sudo apt-get update
else
  echo "✅ PostgreSQL APT repo already configured."
fi


# 3) Install PostgreSQL 17 client tools (pg_restore, psql, etc.)
if ! command -v /usr/lib/postgresql/17/bin/pg_restore >/dev/null 2>&1; then
  echo "📦 Installing PostgreSQL 17 client tools..."
  sudo apt-get install -y postgresql-client-17
else
  echo "✅ PostgreSQL 17 client tools already installed."
fi



# 1) Ensure `python` points to python3 (optional; uv handles Python)
if ! command -v python >/dev/null 2>&1; then
  echo "🔗 Creating symlink: python -> python3"
  sudo ln -s /usr/bin/python3 /usr/bin/python
fi

# 2) Install uv CLI as azureuser if not already present
if ! sudo -u "$USERNAME" bash -c 'command -v uv >/dev/null 2>&1'; then
  echo "⬇️ Installing uv CLI into ${USER_HOME}/.local/bin..."
  sudo -u "$USERNAME" HOME="$USER_HOME" curl -LsSf https://astral.sh/uv/install.sh | sudo -u "$USERNAME" HOME="$USER_HOME" sh
else
  echo "✅ uv is already installed in ${USER_HOME}"
fi

# 3) Ensure ~/.local/bin is in PATH for azureuser's bashrc
echo "🔧 Ensuring ~/.local/bin is in PATH in ${USER_HOME}/.bashrc..."
sudo -u "$USERNAME" bash -c "
  if ! grep -Fxq 'export PATH=\"\$HOME/.local/bin:\$PATH\"' ${USER_HOME}/.bashrc; then
    echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ${USER_HOME}/.bashrc
    echo '✅ Added ~/.local/bin to PATH in .bashrc'
  else
    echo '✅ PATH already configured in .bashrc'
  fi
"

# 4) Create virtual environment using uv if it doesn't exist
if [ ! -d "$VENV_PATH" ]; then
  echo "🐍 Creating UV virtual environment at $VENV_PATH..."
  sudo -u "$USERNAME" bash -c "
    export PATH=\$HOME/.local/bin:\$PATH
    cd $USER_HOME
    uv venv
  "
  echo "✅ UV virtual environment created."
else
  echo "✅ Virtual environment already exists at $VENV_PATH."
fi

# 6) Ensure ~/.local/bin is in PATH for azureuser's bashrc
echo "🔧 Ensuring ~/.local/bin is in PATH in ${USER_HOME}/.bashrc..."
sudo -u "$USERNAME" bash -c "
  if ! grep -Fxq 'export PATH=\"\$HOME/.local/bin:\$PATH\"' ${USER_HOME}/.bashrc; then
    echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ${USER_HOME}/.bashrc
    echo '✅ Added ~/.local/bin to PATH in .bashrc'
  else
    echo '✅ PATH already configured in .bashrc'
  fi
"

# 7) Set project path and check for pyproject.toml
PROJECT_PATH="${USER_HOME}/scripts"
PYPROJECT_FILE="${PROJECT_PATH}/pyproject.toml"

if [ ! -f "$PYPROJECT_FILE" ]; then
  echo "❌ ERROR: pyproject.toml not found in $PROJECT_PATH"
  exit 1
fi

echo "📁 Found pyproject.toml in: $PROJECT_PATH"

# 8) Setup uv environment and install dependencies
echo "🐍 Setting up uv environment and installing dependencies..."
sudo -u "$USERNAME" bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $PROJECT_PATH
  
  # Create/sync uv environment based on pyproject.toml
  echo '📦 Running uv sync to create environment and install dependencies...'
  uv sync
  
  echo '✅ uv environment created and dependencies installed'
"

# 9) Activate the environment and verify it's working
echo "🔄 Activating uv environment..."
sudo -u "$USERNAME" bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $PROJECT_PATH
  
  # Source the virtual environment
  source .venv/bin/activate
  
  echo '✅ Virtual environment activated'
  echo '🐍 Python version:' \$(python --version)
  echo '📍 Python location:' \$(which python)
  echo '📦 Pip location:' \$(which pip)
  echo '📦 uv version:' \$(uv --version)
  
  # Show installed packages
  echo '📋 Installed packages:'
  pip list
"

# 10) Install wheel file if it exists
echo "🎯 Installing wheel file..."
sudo -u "$USERNAME" bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  cd $PROJECT_PATH
  
  # Check if dist directory and wheel files exist
  if [ -d \"$DIST_PATH\" ] && ls $DIST_PATH/*.whl >/dev/null 2>&1; then
    echo '📦 Installing wheel file(s) from dist directory...'
    source .venv/bin/activate
    uv pip install $DIST_PATH/*.whl
    echo '✅ Wheel file(s) installed successfully'
  else
    echo '⚠️ No wheel files found in $DIST_PATH - skipping wheel installation'
    echo '💡 You can build and install the wheel later with:'
    echo '   cd $PROJECT_PATH'
    echo '   source .venv/bin/activate'
    echo '   python -m build'
    echo '   uv pip install dist/*.whl'
  fi
"

# 11) Add activation helper to bashrc
echo "🔧 Adding uv environment activation helper to .bashrc..."
sudo -u "$USERNAME" bash -c "
  ACTIVATION_ALIAS='alias activate-project=\"cd ${PROJECT_PATH} && source .venv/bin/activate\"'
  if ! grep -Fq 'alias activate-project=' ${USER_HOME}/.bashrc; then
    echo '' >> ${USER_HOME}/.bashrc
    echo '# UV Project Environment Activation' >> ${USER_HOME}/.bashrc
    echo \"\$ACTIVATION_ALIAS\" >> ${USER_HOME}/.bashrc
    echo '✅ Added activate-project alias to .bashrc'
  else
    echo '✅ activate-project alias already exists in .bashrc'
  fi
"

# 12) Add auto-activation on login (optional)
echo "🔧 Adding auto-activation on project directory entry to .bashrc..."
sudo -u "$USERNAME" bash -c "
  AUTO_ACTIVATE_CODE='
# Auto-activate UV environment when entering project directory
if [[ \"\$PWD\" == \"${PROJECT_PATH}\"* ]] && [[ -f \"${PROJECT_PATH}/.venv/bin/activate\" ]] && [[ -z \"\$VIRTUAL_ENV\" ]]; then
  echo \"🐍 Auto-activating project environment...\"
  source ${PROJECT_PATH}/.venv/bin/activate
fi'

  if ! grep -Fq 'Auto-activate UV environment' ${USER_HOME}/.bashrc; then
    echo \"\$AUTO_ACTIVATE_CODE\" >> ${USER_HOME}/.bashrc
    echo '✅ Added auto-activation on directory entry to .bashrc'
  else
    echo '✅ Auto-activation already configured in .bashrc'
  fi
"

echo "✅ Setup complete! UV environment created, dependencies installed, and wheel file installed."
echo ""
echo "🎉 The virtual environment is now active in your current session!"
echo ""
echo "To manually activate the environment in future sessions:"
echo "  cd ${PROJECT_PATH}"
echo "  source .venv/bin/activate"