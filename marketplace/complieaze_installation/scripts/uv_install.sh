#!/usr/bin/env bash
set -euo pipefail

USERNAME="azureuser"
USER_HOME="/home/${USERNAME}"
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


# 4) Ensure `python` points to python3
if ! command -v python >/dev/null 2>&1; then
  echo "🔗 Creating symlink: python -> python3"
  sudo ln -s /usr/bin/python3 /usr/bin/python
fi

# 5) Install uv CLI as azureuser if not already present
if ! sudo -u "$USERNAME" bash -c 'command -v uv >/dev/null 2>&1'; then
  echo "⬇️ Installing uv CLI into ${USER_HOME}/.local/bin..."
  sudo -u "$USERNAME" HOME="$USER_HOME" curl -LsSf https://astral.sh/uv/install.sh | sudo -u "$USERNAME" HOME="$USER_HOME" sh
else
  echo "✅ uv is already installed in ${USER_HOME}"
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

# 7) Create virtual environment if it doesn't exist
if [ ! -d "$VENV_PATH" ]; then
  echo "🐍 Creating Python virtual environment at $VENV_PATH..."
  sudo -u "$USERNAME" python3 -m venv "$VENV_PATH"
  echo "✅ Virtual environment created."
else
  echo "✅ Virtual environment already exists."
fi

# 8) Set project path and check for pyproject.toml
PROJECT_PATH="${USER_HOME}/scripts"
PYPROJECT_FILE="${PROJECT_PATH}/pyproject.toml"

if [ ! -f "$PYPROJECT_FILE" ]; then
  echo "❌ ERROR: pyproject.toml not found in $PROJECT_PATH"
  exit 1
fi

echo "📁 Found pyproject.toml in: $PROJECT_PATH"

# 9) Install Python dependencies via uv
echo "📦 Installing dependencies using uv and pyproject.toml..."
sudo -u "$USERNAME" bash -c "
  export PATH=\$HOME/.local/bin:\$PATH
  source $VENV_PATH/bin/activate
  cd $PROJECT_PATH
  uv pip install --break-system-packages --upgrade pip
  uv pip install --break-system-packages hatch
  uv pip install --break-system-packages .
"

echo "✅ Python, virtualenv, uv, PostgreSQL 17 client, and all dependencies are fully set up."
