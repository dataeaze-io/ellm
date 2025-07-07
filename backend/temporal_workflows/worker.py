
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
from workflows.azure_meter_billing_workflow import AzureMeteredBillingWorkflow
# Import activities - importing the modules, not the functions directly
from activities import azure_activities, db_activities, user_activities, metered_billing_activities

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

config_file = "temporal_config.toml"
# Load the config file
config = toml.load(config_file)
temporal_host = config["TEMPORAL_HOST"]
temporal_port = config["TEMPORAL_PORT"]
task_queue = config["TASK_QUEUE"]
BILLING_task_queue = config["BILLING_TASK_QUEUE"]
temporal_url = f"{temporal_host}:{temporal_port}"

async def main():
    """Main function to start Temporal workers"""
    try:
        # Connect to Temporal server
        client = await Client.connect(temporal_url)
        logger.info(f"Connected to Temporal server at {temporal_url}")
        
        # Create workers for different task queues
        workers = []
        
        # Main subscription worker
        subscription_worker = Worker(
            client,
            task_queue=task_queue,
            workflows=[
                SubscriptionWorkflow,
            ],
            activities=[
                # Azure activities
                azure_activities.get_subscription_details,
                azure_activities.activate_subscription,
                azure_activities.list_available_plans,
                
                # Database activities
                db_activities.store_user_subscription,
                db_activities.store_subscription_details,
                db_activities.update_subscription_status,
                db_activities.store_plan_details,
                db_activities.update_subscription_plan,
                db_activities.check_trial_plan, 
                # User activities
                user_activities.send_invitation_email,
            ],
        )
        workers.append(subscription_worker)
        
        # Billing worker (separate task queue for better resource management)
        billing_worker = Worker(
            client,
            task_queue=BILLING_task_queue,
            workflows=[
                AzureMeteredBillingWorkflow,
            ],
            activities=[
                # Metered Billing activities
                metered_billing_activities.get_access_token,
                metered_billing_activities.process_and_send_usage_events,
                metered_billing_activities.signal_subscription_workflow,
            ],
        )
        workers.append(billing_worker)
        
        logger.info("Workers created successfully")
        logger.info(f"Subscription worker listening on task queue: {task_queue}")
        logger.info(f"Billing worker listening on task queue: {BILLING_task_queue}")
        
        # Start all workers concurrently
        worker_tasks = []
        for i, worker in enumerate(workers):
            task = asyncio.create_task(
                start_worker(worker, f"Worker-{i+1}")
            )
            worker_tasks.append(task)
        
        # Wait for all workers to complete (they run indefinitely)
        await asyncio.gather(*worker_tasks)
        
    except KeyboardInterrupt:
        logger.info("Received shutdown signal, stopping workers...")
    except Exception as e:
        logger.error(f"Error in main function: {str(e)}")
        raise
    finally:
        logger.info("Workers shutdown complete")

async def start_worker(worker: Worker, worker_name: str):
    """Start a single worker with error handling"""
    try:
        logger.info(f"{worker_name} started, listening for tasks...")
        async with worker:
            # Worker runs until shut down
            await asyncio.Future()
    except Exception as e:
        logger.error(f"Error in {worker_name}: {str(e)}")
        raise

if __name__ == "__main__":
    asyncio.run(main())