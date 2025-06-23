#!/bin/bash

# Define the cron job command for data ingestion
DATABASE_UPDATE_COMMAND="bash /home/azureuser/scripts/database_update.sh"

# Get the current time and add 2 minutes
RUN_MINUTE=$(date -d "+1 minutes" +'%M')
RUN_HOUR=$(date -d "+1 minutes" +'%H')

# Define the cron job entry
DATABASE_UPDATE_CRON_JOB="$RUN_MINUTE $RUN_HOUR * * * $DATABASE_UPDATE_COMMAND"

# Add the one-time cron job
echo "Scheduling data ingestion to run 1 minutes after installation..."
(crontab -l 2>/dev/null; echo "$DATABASE_UPDATE_CRON_JOB") | crontab -

echo "Data ingestion cron job scheduled at $RUN_HOUR:$RUN_MINUTE."
# complieaze_installation/scripts/setup_database_update_cron_job.sh