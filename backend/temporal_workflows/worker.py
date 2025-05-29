
import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__) + "/.."))

import asyncio
import logging
from temporalio.client import Client
from temporalio.worker import Worker
import toml

# Import workflow definition
from workflows.subscription_workflow import SubscriptionWorkflow

# Import activities - importing the modules, not the functions directly
from activities import azure_activities, db_activities, user_activities

# Configure logging
logging.basicConfig(level=logging.INFO)

config_file = "temporal_config.toml"
# Load the config file
config = toml.load(config_file)
temporal_host = config["TEMPORAL_HOST"]
temporal_port = config["TEMPORAL_PORT"]
task_queue = config["TASK_QUEUE"]
temporal_url = f"{temporal_host}:{temporal_port}"

async def main():
    # Connect to Temporal server
    client = await Client.connect(temporal_url)
    
    # Create a worker
    async with Worker(
        client,
        task_queue=task_queue,
        workflows=[SubscriptionWorkflow],
        activities=[
            # Register all activities explicitly
            azure_activities.get_subscription_details,
            azure_activities.activate_subscription,
            db_activities.store_user_subscription,
            db_activities.store_subscription_details,
            user_activities.send_invitation_email,
            azure_activities.list_available_plans,
            db_activities.update_subscription_status,
            db_activities.store_plan_details,
            db_activities.update_subscription_plan 
        ],
    ):
        # Worker runs until shut down
        logging.info("Worker started, listening for tasks...")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())