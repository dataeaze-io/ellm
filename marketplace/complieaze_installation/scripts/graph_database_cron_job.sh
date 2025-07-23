#!/bin/bash

# graph_database_cron_job.sh
# Schedules a one-time cron job to run the graph database ingestion

# Step 1: Calculate time 1 minute from now
RUN_MIN=$(date -d "+1 minute" "+%M")
RUN_HOUR=$(date -d "+1 minute" "+%H")
RUN_DAY=$(date "+%d")
RUN_MONTH=$(date "+%m")

# Step 2: Create temp script to run ingestion + remove itself from crontab
TEMP_SCRIPT="/home/azureuser/scripts/execute_graph_ingestion_and_remove_cron.sh"

cat <<EOF > "$TEMP_SCRIPT"
#!/bin/bash

# ✅ Run the actual ingestion script
bash /home/azureuser/scripts/graph_database.sh >> /home/azureuser/graph_ingestion_log.txt 2>&1

# ✅ Remove this job from crontab
crontab -l | grep -v "bash $TEMP_SCRIPT" | crontab -
EOF

chmod +x "$TEMP_SCRIPT"

# Step 3: Define and schedule the cron job
CRON_JOB="$RUN_MIN $RUN_HOUR $RUN_DAY $RUN_MONTH * bash $TEMP_SCRIPT"

# Add the job to crontab
echo "📝 Scheduling one-time graph ingestion cron job at $RUN_HOUR:$RUN_MIN on $RUN_DAY/$RUN_MONTH..."
(crontab -l 2>/dev/null | grep -vF "$TEMP_SCRIPT"; echo "$CRON_JOB") | crontab -

echo "✅ Cron job scheduled. It will self-remove after execution."


