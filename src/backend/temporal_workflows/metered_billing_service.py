# billing_starter.py
import asyncio
from temporalio.client import Client
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class MeteredBillingWorkflow:
    """Class to handle metered billing workflow"""
    
    def __init__(self, cfg):
        self.cfg = cfg
        self.tenant_id = self.cfg["TEMPORAL"]['TENANT_ID']
        self.client_id = self.cfg["TEMPORAL"]['CLIENT_ID']
        self.client_secret = self.cfg["TEMPORAL"]['CLIENT_SECRET']
        self.billing_task_queue = self.cfg["TEMPORAL"]["BILLING_TASK_QUEUE"]
        self.temporal_url = self.cfg["TEMPORAL"]["TEMPORAL_URL"]
        self.billing_workflow_id = self.cfg["TEMPORAL"]["BILLING_WORKFLOW_ID"]

    async def start_workflow(self):
        """Start the metered billing workflow"""
        client = await Client.connect(self.temporal_url)
        workflow_handle = await client.start_workflow(
            "AzureMeteredBillingWorkflow",
            args=[self.tenant_id, self.client_id, self.client_secret],
            id=self.billing_workflow_id,
            task_queue=self.billing_task_queue
        )
        print(f"Billing workflow started: {workflow_handle}")
        return workflow_handle

if __name__ == "__main__":
    asyncio.run(MeteredBillingWorkflow.start_billing_workflow())