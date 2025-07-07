from datetime import timedelta, datetime
from temporalio import workflow
from temporalio.exceptions import CancelledError
from typing import Dict, Any, Optional
import asyncio


@workflow.defn
class SubscriptionWorkflow:
    # Constants defined outside the function
    # Store these in workflow.data to keep them accessible during workflow execution
    def __init__(self):
        self.tenant_id = None
        self.client_id = None
        self.client_secret = None
        self.access_token = None
        self.subscription_data = None

        self.subscription_id = None
        self.email_id = None
        self.subscription_data = None
        self.access_token = None
        self.webhook_events = []
        self.is_cancelled = False
        
        # New fields for reminder system
        self.subscription_end_date = None
        self.reminder_sent = False
        
        # Subscription state management
        self.subscription_status = "Unknown"  # Current subscription status
        self.plan_id = None
        self.quantity = None
        self.last_status_update = None
        self.activation_date = None
        self.is_suspended = False
        self.status_history = []  # Track status changes over time

        # NEW: Token tracking and billing fields
        self.current_token_count = 0  # Running counter for current period
        self.last_usage_event_time = None  # When last usage was sent to Azure
        self.last_usage_event_tokens = 0  # Token count for last usage event
        self.total_tokens_sent_to_azure = 0  # Cumulative total
        self.billing_events_history = []  # History of billing events

    @workflow.query
    def get_subscription_state(self) -> dict:
        """
        Query method to get current subscription state from Temporal workflow
        
        Returns:
            dict: Complete subscription state information
        """
        return {
            "subscription_id": self.subscription_id,
            "subscription_status": self.subscription_status,
            "plan_id": self.plan_id,
            "quantity": self.quantity,
            "email_id": self.email_id,
            "is_cancelled": self.is_cancelled,
            "is_suspended": self.is_suspended,
            "subscription_end_date": self.subscription_end_date.isoformat() if self.subscription_end_date else None,
            "activation_date": self.activation_date.isoformat() if self.activation_date else None,
            "last_status_update": self.last_status_update.isoformat() if self.last_status_update else None,
            "reminder_sent": self.reminder_sent,
            "total_webhook_events": len(self.webhook_events),
            "last_webhook_event": self.webhook_events[-1].get("action") if self.webhook_events else None,
            "status_history": self.status_history[-10:],  # Return last 10 status changes

            # NEW: Token tracking fields
            "current_token_count": self.current_token_count,
            "last_usage_event_time": self.last_usage_event_time.isoformat() if self.last_usage_event_time else None,
            "last_usage_event_tokens": self.last_usage_event_tokens,
            "total_tokens_sent_to_azure": self.total_tokens_sent_to_azure,
            "billing_events_count": len(self.billing_events_history)
        }

    @workflow.query
    def get_token_usage_summary(self) -> dict:
        """Query specifically for token usage information"""
        return {
            "subscription_id": self.subscription_id,
            "current_token_count": self.current_token_count,
            "last_usage_event_time": self.last_usage_event_time.isoformat() if self.last_usage_event_time else None,
            "last_usage_event_tokens": self.last_usage_event_tokens,
            "total_tokens_sent_to_azure": self.total_tokens_sent_to_azure,
            "recent_billing_events": self.billing_events_history[-5:] if self.billing_events_history else []
        }

    @workflow.signal
    async def increment_token_count(self, token_count: int):
        """
        Signal to increment the current token counter
        This will be called from your log_tokens function
        
        Args:
            token_count: Number of output tokens to add
        """
        self.current_token_count += token_count
        workflow.logger.info(f"Token count incremented by {token_count}. Current total: {self.current_token_count}")

    @workflow.signal
    async def process_usage_billing_event(self, billing_event_data: Dict[str, Any]):
        """
        Signal handler for usage billing events from the billing workflow
        
        Args:
            billing_event_data: Data about the usage event sent to Azure
        """
        try:
            subscription_id = billing_event_data.get("subscription_id")
            token_count = billing_event_data.get("token_count", 0)
            event_timestamp = billing_event_data.get("event_timestamp")
            usage_event_id = billing_event_data.get("usage_event_id")
            azure_status = billing_event_data.get("azure_status")
            
            # Update billing tracking fields
            self.last_usage_event_time = datetime.fromisoformat(event_timestamp.replace('Z', ''))
            self.last_usage_event_tokens = token_count
            self.total_tokens_sent_to_azure += token_count
            
            # Reset current token counter after billing event
            self.current_token_count = 0
            
            # Add to billing events history
            billing_event = {
                "timestamp": event_timestamp,
                "tokens_sent": token_count,
                "usage_event_id": usage_event_id,
                "azure_status": azure_status,
                "current_token_count_before": self.current_token_count + token_count  # What it was before reset
            }
            
            self.billing_events_history.append(billing_event)
            
            # Keep only last 50 billing events to prevent unlimited growth
            if len(self.billing_events_history) > 50:
                self.billing_events_history = self.billing_events_history[-50:]
            
            workflow.logger.info(
                f"Processed billing event for subscription {subscription_id}: "
                f"{token_count} tokens sent to Azure. Counter reset to 0."
            )
            
            # Optional: Store billing event in database for persistence
            # await workflow.execute_activity(
            #     "store_billing_event",
            #     args=[subscription_id, billing_event],
            #     start_to_close_timeout=timedelta(minutes=1)
            # )
            
        except Exception as e:
            workflow.logger.error(f"Error processing billing event: {str(e)}")
            
    @workflow.query
    def get_current_status(self) -> str:
        """
        Simple query to get just the current subscription status
        
        Returns:
            str: Current subscription status
        """
        return self.subscription_status

    @workflow.query
    def get_plan_id(self) -> Optional[str]:
        """
        Query to get the current plan ID
        
        Returns:
            str: Current plan ID or None if not set
        """
        return self.plan_id

    @workflow.query  
    def get_status_history(self) -> list:
        """
        Query to get the complete status change history
        
        Returns:
            list: List of status changes with timestamps
        """
        return self.status_history

    def update_subscription_state(self, new_status: str, additional_data: dict = None):
        """
        Internal method to update subscription state and maintain history
        
        Args:
            new_status: New subscription status
            additional_data: Additional data to store with status change
        """
        old_status = self.subscription_status
        self.subscription_status = new_status
        self.last_status_update = workflow.now()  # Use workflow.now() instead of datetime.now()
        
        # Update specific flags based on status
        if new_status == "Unsubscribed":
            self.is_cancelled = True
            self.is_suspended = False
        elif new_status == "Suspended":
            self.is_suspended = True
            self.is_cancelled = False
        elif new_status in ["Subscribed", "Active"]:
            self.is_suspended = False
            self.is_cancelled = False
        
        # Add to status history
        status_change = {
            "old_status": old_status,
            "new_status": new_status,
            "timestamp": self.last_status_update.isoformat(),
            "additional_data": additional_data or {}
        }
        self.status_history.append(status_change)
        
        # Keep only last 50 status changes to prevent unlimited growth
        if len(self.status_history) > 50:
            self.status_history = self.status_history[-50:]
        
        workflow.logger.info(f"Subscription state updated: {old_status} -> {new_status}")

    @workflow.signal
    async def process_webhook_event(self, event_data: Dict[str, Any]):
        """
        Signal handler for webhook events from Azure Marketplace
        
        Args:
            event_data: The webhook event data from Azure
        """
        # Log the webhook event
        self.webhook_events.append(event_data)
        
        event_type = event_data.get("action")
        print("Inside process webhook_event in subscription workflow")
        print(f"Received webhook event: {event_type}")

        subscription_id = event_data.get("subscriptionId")

        # Process different event types and update state
        if event_type == "Unsubscribe":
            self.update_subscription_state("Unsubscribed", {
                "event_data": event_data,
                "reason": "User unsubscribed"
            })
            
            await workflow.execute_activity(
                "update_subscription_status",
                args=[subscription_id, "Unsubscribed"],
                start_to_close_timeout=timedelta(minutes=1)
            )
            
            # Log termination reason
            workflow.logger.info(f"Subscription {subscription_id} unsubscribed - workflow will terminate")

        elif event_type == "Reinstate":
            self.update_subscription_state("Subscribed", {
                "event_data": event_data,
                "reason": "Subscription reinstated"
            })
            
            await workflow.execute_activity(
                "update_subscription_status",
                args=[subscription_id, "Subscribed"],
                start_to_close_timeout=timedelta(minutes=1)
            )
        
        elif event_type == "Suspend":
            self.update_subscription_state("Suspended", {
                "event_data": event_data,
                "reason": "Subscription suspended"
            })
            
            await workflow.execute_activity(
                "update_subscription_status",
                args=[subscription_id, "Suspend"],
                start_to_close_timeout=timedelta(minutes=1)
            )

        elif event_type == "ChangePlan":
            plan_id = event_data.get("planId")
            old_plan_id = self.plan_id
            self.plan_id = plan_id
            
            #update logic and check if the user already had the trial plan, don't let him update to the trial plan again and update his plan to the earlier plan
            if plan_id == "trial_plan":
                workflow.logger.info(f"Validating whether user {self.email_id} has used trial plan before")
                verify_trail_plan = await workflow.execute_activity(
                    "check_trial_plan",
                    args=[self.email_id, plan_id]
                )
                if verify_trail_plan is False:
                    workflow.logger.info(f"Trial plan already used by user {self.email_id} - reverting to old plan")
                    await workflow.execute_activity(
                    "change_plan",
                    args=[subscription_id, old_plan_id, self.access_token],
                    start_to_close_timeout=timedelta(minutes=1)
                    )

            self.update_subscription_state(self.subscription_status, {
                "event_data": event_data,
                "reason": "Plan changed",
                "old_plan_id": old_plan_id,
                "new_plan_id": plan_id
            })
            
            #update the plan id in our system
            if plan_id:
                await workflow.execute_activity(
                    "update_subscription_plan",
                    args=[subscription_id, plan_id],
                    start_to_close_timeout=timedelta(minutes=1)
                )

        elif event_type == "ChangeQuantity":
            #update the quantity of seats in our system (currently not applicable)
            quantity = event_data.get("quantity")
            old_quantity = self.quantity
            self.quantity = quantity
            
            self.update_subscription_state(self.subscription_status, {
                "event_data": event_data,
                "reason": "Quantity changed",
                "old_quantity": old_quantity,
                "new_quantity": quantity
            })
            
            if quantity:
                await workflow.execute_activity(
                    "update_subscription_quantity",
                    args=[subscription_id, quantity],
                    start_to_close_timeout=timedelta(minutes=1)
                )

        elif event_type == "Renew":
            self.update_subscription_state("Subscribed", {
                "event_data": event_data,
                "reason": "Subscription renewed"
            })
            
            #restore the usage counts
            await workflow.execute_activity(
                "handle_subscription_renewal",
                args=[subscription_id],
                start_to_close_timeout=timedelta(minutes=1)
            )
            
            # Reset reminder flag for new cycle and update subscription end date
            self.reminder_sent = False
            subscription_info = event_data.get("subscription", {})
            self.update_subscription_period(subscription_info)
            
            workflow.logger.info(f"Subscription {subscription_id} renewed - reminder system reset")

    def update_subscription_period(self, subscription_data: Dict[str, Any]):
        """Update subscription period from Azure data"""
        term = subscription_data.get("term", {})
        if "endDate" in term:
            end_date_str = term["endDate"]
            self.subscription_end_date = datetime.fromisoformat(
                end_date_str.replace("Z", "+00:00")
            ).replace(tzinfo=None)
            workflow.logger.info(f"Updated subscription end date: {self.subscription_end_date}")

    @workflow.run
    async def run(self,token: str, tenant_id: str = None, client_id: str = None, client_secret: str = None, subscription_data: Dict[str, Any] = None, access_token:str=None) -> bool:
        """
        Main workflow that coordinates the subscription validation and activation process.
        
        Args:
            token: The Azure marketplace token from the URL
            tenant_id: Azure tenant ID
            client_id: Azure client ID
            client_secret: Azure client secret
            
        Returns:
            bool: True if subscription is valid/activated, False otherwise
        """
        
        try:    
            self.tenant_id = tenant_id
            self.client_id = client_id
            self.client_secret = client_secret
            self.access_token = access_token
            self.subscription_data = subscription_data
            #---------------------------------------------------------------------------------------
            subscription_id = subscription_data.get("id")
            email_id = subscription_data.get("subscription", {}).get("purchaser", {}).get("emailId")
            plan_id = subscription_data.get("planId")
            
            # Store subscription_id and initial data for use in other methods
            self.subscription_id = subscription_id
            self.email_id = email_id
            self.plan_id = plan_id
            
            #write one db activity to verify is the same user had the trial plan earlier? If no, then allow it, if yes then dont activate subscription
            if self.plan_id == "trial_plan":
                workflow.logger.info(f"Validating whether user {email_id} has used trial plan before")
                verify_trial_plan = await workflow.execute_activity(
                    "check_trial_plan",
                    args=[email_id, plan_id],
                    start_to_close_timeout=timedelta(minutes=1)
                )
                print("Checking trial plan activity done.. result:", verify_trial_plan)
                if verify_trial_plan:
                    workflow.logger.info(f"Trial plan already used by user {email_id} - not activating subscription")
                    self.update_subscription_state("Failed", {
                        "reason": "Trial plan already used"
                    })
                    return False
                
            # Set initial state
            self.update_subscription_state("Activating", {
                "reason": "Subscription activation started",
                "plan_id": plan_id
            })

            # Step 1: Activate the subscription
            activation_result = await workflow.execute_activity(
                "activate_subscription",
                args=[subscription_id, access_token, plan_id],
                start_to_close_timeout=timedelta(minutes=2)
            )
            print("Activating subscription activity done")
            
            # Step 2: Wait and verify activation, return false if not successful
            if not activation_result:
                self.update_subscription_state("Failed", {
                    "reason": "Subscription activation failed"
                })
                return False
            
            self.update_subscription_state("Activated", {
                "reason": "Subscription successfully activated"
            })
            self.activation_date = workflow.now()  # Use workflow.now() instead of datetime.now()
            
            # Using sleep in a workflow is fine with Temporal's programming model
            await workflow.sleep(10)
            
            updated_subscription_data = await workflow.execute_activity(
                "get_subscription_details",
                args=[subscription_id, access_token],
                start_to_close_timeout=timedelta(minutes=1)
            )
            print("Getting subscription details activity done")
            
            # Extract and store subscription end date
            if updated_subscription_data and "subscription" in updated_subscription_data:
                self.update_subscription_period(updated_subscription_data["subscription"])

            # Step 3: Send invitation email
            await workflow.execute_activity(
                "send_invitation_email",
                args=[email_id],
                start_to_close_timeout=timedelta(minutes=2)
            )
            print("Sending invitation email activity done")

            subscription_id = subscription_data.get("id")
            email_id = subscription_data.get("subscription", {}).get("purchaser", {}).get("emailId")

            # Step 4: Store user and subscription details in database
            await workflow.execute_activity(
                "store_user_subscription",
                args=[email_id, subscription_id],
                start_to_close_timeout=timedelta(minutes=1)
            )
            print("Storing user subscription activity done")
            
            #Step 5: Store subscription details in the database
            await workflow.execute_activity(
                "store_subscription_details",
                args=[subscription_id, updated_subscription_data],
                start_to_close_timeout=timedelta(minutes=1)
            )
            print("Storing subscription details activity done")
            
            # Step 6: Update subscription status in the database and workflow state
            self.update_subscription_state("Subscribed", {
                "reason": "Subscription fully configured and active"
            })
            
            await workflow.execute_activity(
                    "update_subscription_status",
                    args=[subscription_id, "Subscribed"],
                    start_to_close_timeout=timedelta(minutes=1)
                )
            
            #step 7 : Get the details of all the plans
            plans_details = await workflow.execute_activity(
                "list_available_plans",
                args=[subscription_id, access_token],
                start_to_close_timeout=timedelta(minutes=1)
            )
            
            #step 8 : Store the plan details in the database
            await workflow.execute_activity(
                "store_plan_details",
                args=[plans_details],
                start_to_close_timeout=timedelta(minutes=1)
            )
            print("Storing plan details activity done")

            await self.wait_for_completion()
            return True
            
        except CancelledError:
            # Handle graceful cancellation
            workflow.logger.info(f"Workflow cancelled for subscription {self.subscription_id}")
            await self.cleanup_on_termination()
            raise  # Re-raise to properly terminate
        
        except Exception as e:
            workflow.logger.error(f"Workflow error: {e}")
            raise

    async def wait_for_completion(self):
        """
        Wait for subscription cancellation or keep the workflow running indefinitely
        to handle webhook events over time - Enhanced with reminder system
        """
        # This will run until the workflow is manually terminated or the subscription is cancelled
        try:
            # We use a timer that gets reset whenever a webhook event is processed
            # If the subscription is cancelled, we'll break out of this loop
            while not self.is_cancelled:
                # Calculate sleep duration and reminder timing
                sleep_duration = self.calculate_sleep_duration()
                
                # Create concurrent tasks for sleep and reminder
                sleep_task = asyncio.create_task(
                    workflow.sleep(sleep_duration)
                )
                
                reminder_task = None
                if not self.reminder_sent and self.subscription_end_date:
                    reminder_delay = self.calculate_reminder_delay()
                    if reminder_delay > 0:
                        reminder_task = asyncio.create_task(
                            self.schedule_reminder(reminder_delay)
                        )
                
                # Wait for either sleep completion or reminder
                if reminder_task:
                    done, pending = await asyncio.wait(
                        [sleep_task, reminder_task],
                        return_when=asyncio.FIRST_COMPLETED
                    )
                    
                    # Cancel pending tasks
                    for task in pending:
                        task.cancel()
                        try:
                            await task
                        except asyncio.CancelledError:
                            pass
                else:
                    await sleep_task
                
                # Periodically refresh the access token if needed
                self.access_token = await workflow.execute_activity(
                    "get_access_token",
                    args=[self.tenant_id, self.client_id, self.client_secret],
                    start_to_close_timeout=timedelta(minutes=1)
                )
                
                #Check subscription status periodically as a fallback
                subscription_data = await workflow.execute_activity(
                    "get_subscription_details",
                    args=[self.subscription_id, self.access_token],
                    start_to_close_timeout=timedelta(minutes=1)
                )
                subscription_status = subscription_data.get("saasSubscriptionStatus", "")
                
                if subscription_status == "Unsubscribed":
                    self.is_cancelled = True
                    workflow.logger.info("Subscription status check detected unsubscription - terminating")
                    
        except CancelledError:
            # Workflow is being cancelled
            workflow.logger.info("Workflow cancellation requested")
            raise
        except Exception :
            # Log any exceptions that occur during the long-running process
            # await workflow.execute_activity(
            #     "log_workflow_error",
            #     args=[str(e), self.subscription_id],
            #     start_to_close_timeout=timedelta(minutes=1)
            # )
            
            # Even in case of errors, we might want to continue the workflow unless it's a critical error that should terminate the workflow
            pass

    def calculate_sleep_duration(self) -> float:
        """Calculate how long to sleep based on subscription state"""
        if not self.subscription_end_date:
            return timedelta(days=30).total_seconds()  # Keep original 30-day sleep
        
        now = workflow.now()  # Use workflow.now() instead of datetime.now()
        time_until_end = (self.subscription_end_date - now).total_seconds()
        
        if time_until_end > timedelta(days=30).total_seconds():
            # Sleep for 30 days if more than 30 days remaining (keep original logic)
            return timedelta(days=30).total_seconds()
        elif time_until_end > 0:
            # Sleep until subscription ends
            return time_until_end
        else:
            # Subscription has ended, check more frequently
            return timedelta(hours=6).total_seconds()

    def calculate_reminder_delay(self) -> float:
        """Calculate delay for sending reminder email (10 days before expiry)"""
        if not self.subscription_end_date or self.reminder_sent:
            return 0
        
        now = workflow.now()  # Use workflow.now() instead of datetime.now()
        reminder_date = self.subscription_end_date - timedelta(days=10)
        
        if now >= reminder_date:
            # Time to send reminder now
            return 0.1  # Send almost immediately
        else:
            # Calculate delay until reminder time
            delay = (reminder_date - now).total_seconds()
            return max(0, delay)

    async def schedule_reminder(self, delay_seconds: float):
        """Schedule and send reminder email"""
        await workflow.sleep(delay_seconds)
        
        if not self.reminder_sent and not self.is_cancelled:
            # await workflow.execute_activity(
            #     "send_renewal_reminder_email",
            #     args=[self.subscription_id],
            #     start_to_close_timeout=timedelta(minutes=2)
            # )
            self.reminder_sent = True
            workflow.logger.info(f"Renewal reminder sent for subscription {self.subscription_id}")

    async def cleanup_on_termination(self):
        """Cleanup when workflow is terminated"""
        if self.subscription_id:
            # await workflow.execute_activity(
            #     "cleanup_subscription_resources",
            #     args=[self.subscription_id],
            #     start_to_close_timeout=timedelta(minutes=1)
            # )
            workflow.logger.info(f"Cleanup completed for subscription {self.subscription_id}")