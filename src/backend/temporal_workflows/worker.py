from src.backend.temporal_workflows.workflows.subscription_workflow import SubscriptionWorkflow
from src.backend.temporal_workflows.workflows.azure_meter_billing_workflow import AzureMeteredBillingWorkflow
from src.backend.temporal_workflows.activities.azure_activities import AzureActivities
from src.backend.temporal_workflows.activities.db_activities import DbActivities
from src.backend.temporal_workflows.activities.user_activities import UserActivities
from src.backend.temporal_workflows.activities.metered_billing_activities import MeteredBillingActivities
from src.backend.core.handler import userdb_handler, relationaldb_handler
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger, setup_standard_logging
import asyncio
from temporalio.client import Client
from temporalio.worker import Worker
import threading
import re
from dynaconf import Dynaconf

setup_standard_logging()

class TemporalWorkerManager:
    def __init__(self, cfg, session, user_db, text_db):
        """
        Initialize Temporal Worker Manager
        
        Args:
            cfg: Configuration object
            session: Flask session object
            user_db: Database handler object
        """
        self.cfg = cfg
        self.session = session
        self.user_db = user_db
        self.text_db = text_db
        # Load temporal configuration
        self.temporal_host = self.cfg["TEMPORAL"]["TEMPORAL_HOST"]
        self.temporal_port = self.cfg["TEMPORAL"]["TEMPORAL_PORT"]
        self.task_queue = self.cfg["TEMPORAL"]["TASK_QUEUE"]
        self.billing_task_queue = self.cfg["TEMPORAL"]["BILLING_TASK_QUEUE"]
        self.temporal_url = f"{self.temporal_host}:{self.temporal_port}"
        
        # Initialize activity classes with dependencies
        self.azure_activities = AzureActivities(cfg=self.cfg)
        self.db_activities = DbActivities(cfg=self.cfg, user_db=self.user_db)
        self.user_activities = UserActivities(cfg=self.cfg, session=self.session, user_db=self.user_db, text_db=self.text_db)
        self.metered_billing_activities = MeteredBillingActivities(cfg=self.cfg, user_db=self.user_db)
        
        logger.bind(phase="saas_temporal_worker").info("TemporalWorkerManager initialized")

    async def get_temporal_client(self):
        """Get a Temporal client instance."""
        return await Client.connect(self.temporal_url)

    async def start_workers(self):
        """Main method to start Temporal workers"""
        try:
            # Connect to Temporal server
            client = await self.get_temporal_client()
            logger.bind(phase="saas_temporal_worker").info(f"Connected to Temporal server at {self.temporal_url}")
            
            # Create workers for different task queues
            workers = []
            
            # Main subscription worker
            subscription_worker = Worker(
                client,
                task_queue=self.task_queue,
                workflows=[
                    SubscriptionWorkflow,
                ],
                activities=[
                    # Azure activities
                    self.azure_activities.get_subscription_details,
                    self.azure_activities.activate_subscription,
                    self.azure_activities.list_available_plans,
                    self.azure_activities.change_plan,
                    
                    # Database activities
                    self.db_activities.store_user_subscription,
                    self.db_activities.store_subscription_details,
                    self.db_activities.update_subscription_status,
                    self.db_activities.store_plan_details,
                    self.db_activities.update_subscription_plan,
                    self.db_activities.check_trial_plan,
                    
                    # User activities
                    self.user_activities.send_invitation_email,
                    # Metered billing activities
                    self.metered_billing_activities.get_access_token,
                ]
            )
            workers.append(subscription_worker)
            
            # Billing worker (separate task queue for better resource management)
            billing_worker = Worker(
                client,
                task_queue=self.billing_task_queue,
                workflows=[
                    AzureMeteredBillingWorkflow,
                ],
                activities=[
                    # Metered Billing activities
                    self.metered_billing_activities.get_access_token,
                    self.metered_billing_activities.process_and_send_usage_events,
                    self.metered_billing_activities.signal_subscription_workflow,
                ],
            )
            workers.append(billing_worker)
            
            logger.bind(phase="saas_temporal_worker").info("Workers created successfully")
            logger.bind(phase="saas_temporal_worker").info(f"Subscription worker listening on task queue: {self.task_queue}")
            logger.bind(phase="saas_temporal_worker").info(f"Billing worker listening on task queue: {self.billing_task_queue}")
            
            # Start all workers concurrently
            worker_tasks = []
            for i, worker in enumerate(workers):
                task = asyncio.create_task(
                    self.start_worker(worker, f"Worker-{i+1}")
                )
                worker_tasks.append(task)
            
            # Wait for all workers to complete (they run indefinitely)
            await asyncio.gather(*worker_tasks)
            
        except KeyboardInterrupt:
            logger.bind(phase="saas_temporal_worker").info("Received shutdown signal, stopping workers...")
        except Exception as e:
            logger.bind(phase="saas_temporal_worker").error(f"Error in start_workers: {str(e)}")
            raise
        finally:
            logger.bind(phase="saas_temporal_worker").info("Workers shutdown complete")

    async def start_worker(self, worker: Worker, worker_name: str):
        """Start a single worker with error handling"""
        try:
            logger.bind(phase="saas_temporal_worker").info(f"{worker_name} started, listening for tasks...")
            async with worker:
                await asyncio.Future()
        except Exception as e:
            logger.error(f"Error in {worker_name}: {str(e)}")
            raise

    def start_workers_async(self):
        """
        Start Temporal workers asynchronously (non-blocking)
        This is useful when you want workers to run alongside your Flask app
        """
        def run_workers():
            """Run workers in a separate event loop"""
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(self.start_workers())
            except Exception as e:
                logger.bind(phase="saas_temporal_worker").error(f"Error in temporal workers: {e}")
            finally:
                loop.close()
        
        
        self.worker_thread = threading.Thread(target=run_workers, daemon=True)
        self.worker_thread.start()
        logger.bind(phase="saas_temporal_worker").info("Temporal workers started in background thread")
        return self.worker_thread

    async def shutdown(self):
        """Graceful shutdown of workers"""
        logger.bind(phase="saas_temporal_worker").info("Shutting down TemporalWorkerManager...")
        # Add any cleanup logic here


# For backward compatibility and standalone execution
async def main():
    """Main function for standalone worker execution (backward compatibility)"""    
    try:
        config_file = "/home/azureuser/config/on_premise_config.toml"
        secret_config_file = "/home/azureuser/config/.secrets.toml"
        secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)

        config = Dynaconf(settings_files=[config_file, secret_config_file])
                
        # Initialize with None values for standalone mode
        worker_manager = TemporalWorkerManager(
            cfg=config,
            session=None,
            user_db = userdb_handler(config=config),
            text_db = relationaldb_handler(config= config),
        )
        
        await worker_manager.start_workers()
        
    except Exception as e:
        logger.bind(phase="saas_temporal_worker").error(f"Error in standalone main function: {str(e)}")
        raise


if __name__ == "__main__":
    asyncio.run(main())