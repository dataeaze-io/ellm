
#!/bin/bash
set -euo pipefail  # Exit on error, undefined var, or pipefail

# ✅ Step 0: Define virtualenv path
UV_ENV_PATH="/home/azureuser/.venv"

# ✅ Step 1: Install and start cron service
echo "📦 Installing cron..."
sudo apt-get update
sudo apt-get install -y cron
sudo systemctl enable cron
sudo systemctl start cron

# ✅ Step 2: Path configurations
CONFIG_PARSER="/home/azureuser/scripts/get_public_regulators.py"
DATAPIPELINE_EXE="/home/azureuser/datapipelineexe"
CONFIG_DIR="/home/azureuser/config"
WHEEL_PATH="/home/azureuser/scripts/dist/*.whl"

# ✅ Step 2.1: Activate uv environment and install wheel package
echo "🔧 Activating uv environment and installing wheel package..."
source "${UV_ENV_PATH}/bin/activate"
uv pip install $WHEEL_PATTERN


echo "📦 Installing wheel package with uv..."
uv pip install $WHEEL_PATH

# ✅ Step 3: Read regulators using virtualenv Python
echo "📄 Reading regulators from azure_config.toml..."
REGULATORS=($("$UV_ENV_PATH" "$CONFIG_PARSER"))

# ✅ Step 4: Remove duplicates and prepare crontab
echo "🧹 Cleaning previous cron entries for these regulators..."
CURRENT_CRONTAB=$(crontab -l 2>/dev/null || true)
for reg in "${REGULATORS[@]}"; do
    escaped_cmd=$(echo "$DATAPIPELINE_EXE" | sed 's/\//\\\//g')
    CURRENT_CRONTAB=$(echo "$CURRENT_CRONTAB" | grep -v "$escaped_cmd.*${reg,,}_data_ingestion_config.toml")
done

# ✅ Step 5: Build new cron jobs
echo "🛠️ Adding new cron jobs..."
START_HOUR=1
CRON_ENTRIES=()
for index in "${!REGULATORS[@]}"; do
    reg="${REGULATORS[$index]}"
    hour=$(( (START_HOUR + index * 2) % 24 ))  # Staggered every 2 hours
    CONFIG_FILE="$CONFIG_DIR/${reg,,}_data_ingestion_config.toml"
    COMMAND="cd /home/azureuser && sudo complieaze_data_ingestion -c \"$CONFIG_FILE\" -t \"pull_and_ingest\""
    CRON_JOB="0 $hour * * * $COMMAND"
    CRON_ENTRIES+=("$CRON_JOB")
done

# ✅ Step 6: Merge and install the crontab
{
    echo "$CURRENT_CRONTAB"
    printf "%s\n" "${CRON_ENTRIES[@]}"
} | crontab -

# ✅ Step 7: Final confirmation
echo "✅ Cron job setup complete. Following jobs scheduled:"
for index in "${!REGULATORS[@]}"; do
    reg="${REGULATORS[$index]}"
    hour=$(( (START_HOUR + index * 2) % 24 ))
    printf "   🔁 %s -> Daily at %02d:00\n" "$reg" "$hour"
done
