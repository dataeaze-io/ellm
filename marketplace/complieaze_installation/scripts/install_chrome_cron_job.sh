#!/bin/bash

# install_chrome_cron_job.sh
# Schedules a one-time cron job to run Chrome installation script

# Step 1: Calculate time 10 minutes from now
RUN_MIN=$(date -d "+10 minutes" "+%M")
RUN_HOUR=$(date -d "+10 minutes" "+%H")
RUN_DAY=$(date "+%d")
RUN_MONTH=$(date "+%m")

# Step 2: Create a temporary script that performs Chrome installation and removes itself from crontab
TEMP_SCRIPT="/home/azureuser/scripts/execute_chrome_install_and_remove_cron.sh"

cat <<EOF > "$TEMP_SCRIPT"
#!/bin/bash

# ✅ Execute Chrome installation
bash /home/azureuser/scripts/install_chrome.sh >> /home/azureuser/chrome_setup.txt 2>&1

# ✅ Remove this job from crontab after execution
crontab -l | grep -v "bash $TEMP_SCRIPT" | crontab -
EOF

chmod +x "$TEMP_SCRIPT"

# Step 3: Define and schedule the cron job
CRON_JOB="$RUN_MIN $RUN_HOUR $RUN_DAY $RUN_MONTH * bash $TEMP_SCRIPT"

# Add the job if not already present
echo "📝 Scheduling one-time Chrome install cron job to run at $RUN_HOUR:$RUN_MIN on $RUN_DAY/$RUN_MONTH..."
(crontab -l 2>/dev/null | grep -vF "$TEMP_SCRIPT"; echo "$CRON_JOB") | crontab -

echo "✅ Cron job added. It will run once and then remove itself."





