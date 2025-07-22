#!/bin/bash

# vector_database_cron_job.sh
# Schedules a one-time cron job to run vector_database.sh after 1 minute

# Log location
LOG_FILE="/home/azureuser/vector_database_migration_log.txt"

# Schedule the job for 1 minute later
CRON_JOB_TIME=$(date -d "+1 minute" +"%M %H %d %m %u")
CRON_COMMAND="bash /home/azureuser/scripts/vector_database.sh >> $LOG_FILE 2>&1"

# Add to user's crontab
( crontab -l 2>/dev/null; echo "$CRON_JOB_TIME $CRON_COMMAND" ) | crontab -



