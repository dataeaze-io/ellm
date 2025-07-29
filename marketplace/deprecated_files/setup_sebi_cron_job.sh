#!/bin/bash

# Define the cron job command for SEBI ingestion
SEBI_COMMAND="bash /home/azureuser/scripts/remaining_database_update_setup.sh"

# Get the current time and add 2 minutes
RUN_MINUTE=$(date -d "+2 minutes" +'%M')
RUN_HOUR=$(date -d "+2 minutes" +'%H')

# Define the cron job entry
SEBI_CRON_JOB="$RUN_MINUTE $RUN_HOUR * * * $SEBI_COMMAND"

# Add the one-time cron job
echo "Scheduling SEBI data ingestion to run 2 minutes after installation..."
(crontab -l 2>/dev/null; echo "$SEBI_CRON_JOB") | crontab -

echo "SEBI ingestion cron job scheduled at $RUN_HOUR:$RUN_MINUTE."
