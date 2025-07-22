#!/bin/bash

# # restore_and_ingest_cron_job.sh
# # Schedules a one-time cron job to restore and ingest data

# Step 1: Calculate time 1 minute from now
RUN_MIN=$(date -d "+1 minute" "+%M")
RUN_HOUR=$(date -d "+1 minute" "+%H")
RUN_DAY=$(date "+%d")
RUN_MONTH=$(date "+%m")

# Step 2: Create a temporary script that performs restore and removes itself from crontab
TEMP_SCRIPT="/home/azureuser/scripts/execute_restore_and_remove_cron.sh"

cat <<EOF > "$TEMP_SCRIPT"
#!/bin/bash

# ✅ Execute your actual restore + ingestion logic
bash /home/azureuser/scripts/restore_and_ingest.sh >> /home/azureuser/restore_log.txt 2>&1

# ✅ Remove this job from crontab after execution
crontab -l | grep -v "bash $TEMP_SCRIPT" | crontab -
EOF

chmod +x "$TEMP_SCRIPT"

# Step 3: Define and schedule the cron job
CRON_JOB="$RUN_MIN $RUN_HOUR $RUN_DAY $RUN_MONTH * bash $TEMP_SCRIPT"

# Add the job if not already present
echo "📝 Scheduling one-time data ingestion cron job to run at $RUN_HOUR:$RUN_MIN on $RUN_DAY/$RUN_MONTH..."
(crontab -l 2>/dev/null | grep -vF "$TEMP_SCRIPT"; echo "$CRON_JOB") | crontab -

echo "✅ Cron job added. It will run once and then remove itself."



