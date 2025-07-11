# billing_starter.py
import toml
import asyncio
import logging
from temporalio.client import Client

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

config = toml.load("temporal_config.toml")

# Configuration
TEMPORAL_URL = config['TEMPORAL_URL']
BILLING_TASK_QUEUE = config['BILLING_TASK_QUEUE']
BILLING_WORKFLOW_ID = config['BILLING_WORKFLOW_ID']

async def start_billing_workflow():
    """Start the Azure metered billing workflow"""
    try:
        # Connect to Temporal
        client = await Client.connect(TEMPORAL_URL)
        
        # Load Azure credentials from config
        tenant_id = config['TENANT_ID']
        client_id = config['CLIENT_ID']
        client_secret = config['CLIENT_SECRET']
        
        print(f"Starting billing workflow with Tenant ID: {tenant_id}, Client ID: {client_id}")
        # Start the workflow
        workflow_handle = await client.start_workflow(
            "AzureMeteredBillingWorkflow",
            args=[tenant_id, client_id, client_secret],
            id=BILLING_WORKFLOW_ID,
            task_queue=BILLING_TASK_QUEUE
        )
    
        logger.info(f"Billing workflow started: {workflow_handle.id}")
        return workflow_handle.id
        
    except Exception as e:
        logger.error(f"Failed to start billing workflow: {str(e)}")
        raise

if __name__ == "__main__":
    asyncio.run(start_billing_workflow())