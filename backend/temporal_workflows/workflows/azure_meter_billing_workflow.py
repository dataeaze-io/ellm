# workflows/billing_workflow.py

from datetime import timedelta, datetime
from temporalio import workflow
from temporalio.exceptions import CancelledError
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass
class UsageBillingEvent:
    """Data class for usage billing events to be sent to subscription workflows"""
    subscription_id: str
    token_count: float
    event_timestamp: str
    usage_event_id: Optional[str] = None
    azure_status: Optional[str] = None

@workflow.defn
class AzureMeteredBillingWorkflow:
    """
    Temporal workflow for Azure metered billing that runs every hour
    to send usage events to Azure and signal subscription workflows
    """
    
    def __init__(self):
        self.tenant_id = None
        self.client_id = None
        self.client_secret = None
        self.access_token = None
        self.last_run_time = None
        self.total_events_sent = 0
        self.failed_events = 0
        self.is_running = True
        
    @workflow.query
    def get_billing_status(self) -> Dict[str, Any]:
        """Query method to get current billing workflow status"""
        return {
            "last_run_time": self.last_run_time.isoformat() if self.last_run_time else None,
            "total_events_sent": self.total_events_sent,
            "failed_events": self.failed_events,
            "is_running": self.is_running,
            "next_run_in_seconds": 3600 if self.is_running else 0
        }
    
    @workflow.signal
    async def stop_billing_workflow(self):
        """Signal to stop the billing workflow"""
        self.is_running = False
        workflow.logger.info("Billing workflow stop signal received")
    
    @workflow.signal
    async def restart_billing_workflow(self):
        """Signal to restart the billing workflow"""
        self.is_running = True
        workflow.logger.info("Billing workflow restart signal received")
    
    @workflow.run
    async def run(self, tenant_id: str, client_id: str, client_secret: str) -> bool:
        """
        Main workflow that runs hourly billing cycles
        
        Args:
            tenant_id: Azure tenant ID
            client_id: Azure client ID  
            client_secret: Azure client secret
            
        Returns:
            bool: True if workflow completed successfully
        """
        
        try:
            self.tenant_id = tenant_id
            self.client_id = client_id
            self.client_secret = client_secret
            
            workflow.logger.info("Azure Metered Billing Workflow started")
            
            while self.is_running:
                try:
                    # Get fresh access token
                    self.access_token = await workflow.execute_activity(
                        "get_access_token",
                        args=[self.tenant_id, self.client_id, self.client_secret],
                        start_to_close_timeout=timedelta(minutes=2)
                    )
                    
                    if not self.access_token:
                        workflow.logger.error("Failed to get access token")
                        await workflow.sleep(300)  # Wait 5 minutes before retry
                        continue
                    
                    # Execute billing cycle
                    billing_result = await self.execute_billing_cycle()
                    
                    if billing_result:
                        self.last_run_time = workflow.now()
                        workflow.logger.info(f"Billing cycle completed successfully at {self.last_run_time}")
                    else:
                        workflow.logger.error("Billing cycle failed")
                        self.failed_events += 1
                    
                    # Sleep for 1 hour before next cycle
                    if self.is_running:
                        await workflow.sleep(timedelta(hours=1).total_seconds())
                    
                except Exception as e:
                    workflow.logger.error(f"Error in billing cycle: {str(e)}")
                    self.failed_events += 1
                    # Wait 5 minutes before retry on error
                    await workflow.sleep(300)
            
            workflow.logger.info("Azure Metered Billing Workflow stopped")
            return True
            
        except CancelledError:
            workflow.logger.info("Billing workflow cancelled")
            raise
        except Exception as e:
            workflow.logger.error(f"Fatal error in billing workflow: {str(e)}")
            raise
    
    async def execute_billing_cycle(self) -> bool:
        """
        Execute a single billing cycle - aggregate usage and send to Azure
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Step 1: Process usage events and send to Azure
            billing_results = await workflow.execute_activity(
                "process_and_send_usage_events",
                args=[self.access_token],
                start_to_close_timeout=timedelta(minutes=10)
            )
            
            if not billing_results or not billing_results.get("success"):
                workflow.logger.error(f"Failed to process usage events: {billing_results.get('error') if billing_results else 'Unknown error'}")
                return False
            
            # Step 2: Signal subscription workflows about sent usage events
            usage_events = billing_results.get("usage_events", [])
            if usage_events:
                await self.signal_subscription_workflows(usage_events)
                self.total_events_sent += len(usage_events)
                workflow.logger.info(f"Processed {len(usage_events)} usage events")
            else:
                workflow.logger.info("No usage events to process")
            
            return True
            
        except Exception as e:
            workflow.logger.error(f"Error in billing cycle execution: {str(e)}")
            return False
    
    async def signal_subscription_workflows(self, usage_events: List[Dict[str, Any]]):
        """
        Signal subscription workflows about usage events that were sent to Azure
        
        Args:
            usage_events: List of usage events that were successfully sent
        """
        try:
            # Group events by subscription_id
            events_by_subscription = {}
            for event in usage_events:
                subscription_id = event.get("subscription_id")
                if subscription_id:
                    if subscription_id not in events_by_subscription:
                        events_by_subscription[subscription_id] = []
                    events_by_subscription[subscription_id].append(event)
            
            # Signal each subscription workflow
            successful_signals = 0
            for subscription_id, events in events_by_subscription.items():
                try:
                    # Create billing event data
                    total_tokens = sum(event.get("total_tokens", 0) for event in events)
                    
                    billing_event = UsageBillingEvent(
                        subscription_id=subscription_id,
                        token_count=total_tokens,
                        event_timestamp=workflow.now().isoformat(),
                        usage_event_id=events[0].get("usage_event_id"),
                        azure_status=events[0].get("azure_status", "Accepted")
                    )
                    
                    # Signal the subscription workflow
                    await workflow.execute_activity(
                        "signal_subscription_workflow",
                        args=[subscription_id, billing_event.__dict__],
                        start_to_close_timeout=timedelta(minutes=1)
                    )
                    
                    successful_signals += 1
                    workflow.logger.info(f"Signaled subscription {subscription_id} with {total_tokens} tokens")
                    
                except Exception as e:
                    workflow.logger.error(f"Failed to signal subscription {subscription_id}: {str(e)}")
                    
            workflow.logger.info(f"Successfully signaled {successful_signals}/{len(events_by_subscription)} subscription workflows")
                    
        except Exception as e:
            workflow.logger.error(f"Error signaling subscription workflows: {str(e)}")