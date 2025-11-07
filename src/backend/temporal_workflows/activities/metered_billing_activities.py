import requests
from datetime import datetime
import uuid
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
import msal
from temporalio import activity
from temporalio.client import Client
from src.backend.temporal_workflows.activities.azure_activities import azure_api_handler
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

@dataclass
class UsageEvent:
    resource_id: str
    quantity: float
    dimension: str
    effective_start_time: str
    plan_id: str

class AzureMarketplaceBilling:
    def __init__(self, access_token: str, api_version: str = "2018-08-31"):
        self.access_token = access_token
        self.api_version = api_version
        self.base_url = "https://marketplaceapi.microsoft.com/api"
        
    def get_headers(self) -> Dict[str, str]:
        """Get common headers for API requests"""
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.access_token}",
            "x-ms-requestid": str(uuid.uuid4()),
            "x-ms-correlationid": str(uuid.uuid4())
        }
    
    def emit_single_usage_event(self, usage_event: UsageEvent) -> Dict:
        """Emit a single usage event to Azure Marketplace"""
        url = f"{self.base_url}/usageEvent?api-version={self.api_version}"
        
        payload = {
            "resourceId": usage_event.resource_id,
            "quantity": usage_event.quantity,
            "dimension": usage_event.dimension,
            "effectiveStartTime": usage_event.effective_start_time,
            "planId": usage_event.plan_id
        }
        
        try:
            response = requests.post(url, headers=self.get_headers(), json=payload)
            
            if response.status_code == 200:
                activity.logger.info(f"Usage event accepted: {response.json()}")
                return {"success": True, "data": response.json()}
            else:
                activity.logger.error(f"Usage event failed: {response.status_code} - {response.text}")
                return {"success": False, "error": response.json()}
                
        except Exception as e:
            activity.logger.error(f"Exception occurred: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def emit_batch_usage_events(self, usage_events: List[UsageEvent]) -> Dict:
        """Emit multiple usage events in a single batch (max 25 events)"""
        if len(usage_events) > 25:
            raise ValueError("Maximum 25 events allowed per batch")
            
        url = f"{self.base_url}/batchUsageEvent?api-version={self.api_version}"
        
        request_payload = {
            "request": [
                {
                    "resourceId": event.resource_id,
                    "quantity": event.quantity,
                    "dimension": event.dimension,
                    "effectiveStartTime": event.effective_start_time,
                    "planId": event.plan_id
                }
                for event in usage_events
            ]
        }
        
        try:
            response = requests.post(url, headers=self.get_headers(), json=request_payload)
            
            if response.status_code == 200:
                activity.logger.info(f"Batch usage events processed: {response.json()}")
                return {"success": True, "data": response.json()}
            else:
                activity.logger.error(f"Batch usage events failed: {response.status_code} - {response.text}")
                return {"success": False, "error": response.json()}
                
        except Exception as e:
            activity.logger.error(f"Exception occurred: {str(e)}")
            return {"success": False, "error": str(e)}


class MeteredBillingActivities:
    """Metered Billing Activities class to handle usage billing operations"""
    
    def __init__(self, cfg, user_db):
        """
        Initialize Metered Billing Activities with dependencies
        
        Args:
            cfg: Configuration object
            user_db: Database handler object
        """
        self.cfg = cfg
        self.user_db = user_db

    def _get_azure_credentials(self):
        """Get Azure credentials from config"""
        return {
            'tenant_id': self.cfg["AUTHENTICATION"]["MICROSOFT"]["TENANT_ID"],
            'client_id': self.cfg["AUTHENTICATION"]["MICROSOFT"]["MICROSOFT_CONSUMER_KEY"],
            'client_secret': self.cfg["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"]
        }

    def _get_temporal_url(self):
        """Get Temporal URL from config"""
        return self.cfg.get("SAAS_DEPLOYMENT", {}).get("TEMPORAL_URL", "localhost:7233")

    def aggregate_hourly_usage(self) -> List[Dict]:
        """Aggregate token usage by hour, subscription, plan, and dimension"""
        try:
            query = """
            SELECT 
                subscription_id,
                plan_id,
                dimension,
                date_trunc('hour', created_at) as hour_start,
                SUM(output) as total_tokens,
                COUNT(*) as event_count
            FROM doctoken 
            WHERE 
                reported_to_azure = FALSE 
                AND created_at >= NOW() - INTERVAL '24 hours'
                AND plan_id <> 'complieaze_saas_trial_plan'
            GROUP BY 
                subscription_id, 
                plan_id, 
                dimension,
                date_trunc('hour', created_at)
            ORDER BY hour_start DESC
            """
            
            result = self.user_db.execute_query(query, {})
            
            usage_events = []
            for row in result:
                usage_events.append({
                    'subscription_id': row[0],
                    'plan_id': row[1],
                    'dimension': row[2],
                    'hour_start': row[3].isoformat(),
                    'total_tokens': row[4],
                    'event_count': row[5]
                })
            
            return usage_events
            
        except Exception as e:
            activity.logger.error(f"Error aggregating hourly usage: {e}")
            return []

    def update_reported_status(self, events: List[UsageEvent], azure_response: Dict):
        """Update the database with Azure response information"""
        try:
            for i, event in enumerate(events):
                if i < len(azure_response.get('result', [])):
                    response_item = azure_response['result'][i]
                    
                    update_query = """
                    UPDATE doctoken 
                    SET 
                        reported_to_azure = TRUE,
                        usage_event_id = :usage_event_id,
                        azure_status = :azure_status,
                        effective_start_time = :effective_start_time
                    WHERE 
                        subscription_id = :subscription_id
                        AND plan_id = :plan_id
                        AND dimension = :dimension
                        AND date_trunc('hour', created_at) = :hour_start
                        AND reported_to_azure = FALSE
                    """
                    
                    hour_start = datetime.fromisoformat(event.effective_start_time.replace('Z', ''))
                    
                    self.user_db.execute_query(update_query, {
                        'usage_event_id': response_item.get('usageEventId'),
                        'azure_status': response_item.get('status'),
                        'effective_start_time': event.effective_start_time,
                        'subscription_id': event.resource_id,
                        'plan_id': event.plan_id,
                        'dimension': event.dimension,
                        'hour_start': hour_start.replace(minute=0, second=0, microsecond=0)
                    })
            
            activity.logger.info("Database updated with Azure response")
            
        except Exception as e:
            activity.logger.error(f"Error updating reported status: {e}")

    @activity.defn
    async def get_access_token(self):
        """
        Get Azure AD access token for billing operations
        
        Returns:
            str: Access token or None if failed
        """
        try:
            from src.backend.temporal_workflows.activities.azure_activities import get_access_token
            
            credentials = self._get_azure_credentials()
            access_token = await get_access_token(
                credentials['tenant_id'],
                credentials['client_id'],
                credentials['client_secret']
            )
            
            if access_token:
                activity.logger.info("Access token obtained successfully for billing")
            else:
                activity.logger.error("Failed to obtain access token for billing")
                
            return access_token
        except Exception as e:
            activity.logger.error(f"Error getting access token for billing: {e}")
            return None
    
    # @activity.defn
    # async def get_access_token(self,tenant_id: str, client_id: str, client_secret: str) -> Optional[str]:
    #     """Get Azure AD access token for API authentication"""
    #     try:
    #         app = msal.ConfidentialClientApplication(
    #             client_id,
    #             authority=f"https://login.microsoftonline.com/{tenant_id}",
    #             client_credential=client_secret
    #         )
    #         scope = ["20e940b3-4c77-4b0b-9a53-9e16a1b010a7/.default"]
    #         result = app.acquire_token_for_client(scopes=scope)
    #         return result.get("access_token")
    #     except Exception as e:
    #         logger.error(f"Failed to get access token: {str(e)}")
    #         return None
        
    @activity.defn
    @azure_api_handler
    async def process_and_send_usage_events(self, access_token: str = None) -> Dict[str, Any]:
        """
        Process usage events and send them to Azure
        
        Args:
            access_token: Optional access token, will get new one if not provided
            
        Returns:
            dict: Processing results
        """
        try:
            # Get access token if not provided
            if not access_token:
                access_token = await self.get_access_token()
            
            if not access_token:
                return {"success": False, "error": "Could not obtain access token"}
            
            # Create Azure billing instance
            azure_billing = AzureMarketplaceBilling(access_token)
            
            # Get aggregated usage data
            usage_data = self.aggregate_hourly_usage()
            
            if not usage_data:
                activity.logger.info("No unreported usage data found")
                return {"success": True, "message": "No data to report"}
            
            # Convert to Azure events
            azure_events = []
            for usage in usage_data:
                event = UsageEvent(
                    resource_id=usage['subscription_id'],
                    quantity=float(usage['total_tokens']) / 10000.0,  # Convert to your billing units
                    dimension=usage['dimension'],
                    effective_start_time=datetime.fromisoformat(usage['hour_start']).isoformat() + 'Z',
                    plan_id=usage['plan_id']
                )
                azure_events.append(event)
            
            # Send events in batches of 25
            results = []
            for i in range(0, len(azure_events), 25):
                batch = azure_events[i:i+25]
                result = azure_billing.emit_batch_usage_events(batch)
                results.append(result)
                
                if result['success']:
                    self.update_reported_status(batch, result['data'])
                    
                    # Signal subscription workflows about billing events
                    for event in batch:
                        billing_event_data = {
                            "subscription_id": event.resource_id,
                            "token_count": int(event.quantity * 10000),  # Convert back to token count
                            "usage_event_id": result['data'].get('result', [{}])[0].get('usageEventId'),
                            "azure_status": result['data'].get('result', [{}])[0].get('status'),
                            "event_timestamp": event.effective_start_time,
                            "dimension_id": event.dimension,
                            "plan_id": event.plan_id
                        }
                        
                        # Signal the subscription workflow
                        await self.signal_subscription_workflow(event.resource_id, billing_event_data)
            
            # Prepare usage events for return
            usage_events = []
            for usage in usage_data:
                usage_events.append({
                    "subscription_id": usage["subscription_id"],
                    "plan_id": usage["plan_id"],
                    "total_tokens": usage["total_tokens"],
                    "hour_start": usage["hour_start"],
                    "event_count": usage["event_count"],
                    "usage_event_id": None,  # Will be updated from Azure response
                    "azure_status": "Accepted"
                })
            
            activity.logger.info(f"Successfully processed {len(usage_events)} usage events")
            return {
                "success": True,
                "usage_events": usage_events,
                "azure_results": results
            }
            
        except Exception as e:
            activity.logger.error(f"Error in process_and_send_usage_events: {str(e)}")
            return {"success": False, "error": str(e)}

    @activity.defn
    async def signal_subscription_workflow(self, subscription_id: str, billing_event_data: Dict[str, Any]):
        """
        Signal a specific subscription workflow about usage billing
        
        Args:
            subscription_id: Subscription ID
            billing_event_data: Billing event data to send
            
        Returns:
            bool: True if signal sent successfully
        """
        try:
            temporal_url = self._get_temporal_url()
            client = await Client.connect(temporal_url)
            
            workflow_handle = client.get_workflow_handle(workflow_id=subscription_id)
            
            await workflow_handle.signal(
                "process_usage_billing_event",
                billing_event_data
            )
            
            activity.logger.info(f"Successfully signaled subscription workflow {subscription_id}")
            return True
            
        except Exception as e:
            activity.logger.error(f"Failed to signal subscription workflow {subscription_id}: {str(e)}")
            return False

    @activity.defn
    async def store_billing_event(self, billing_event_data: Dict[str, Any]):
        """
        Store billing event in database for audit purposes
        
        Args:
            billing_event_data: Billing event data to store
            
        Returns:
            bool: True if stored successfully, False otherwise
        """
        try:
            query = """
                INSERT INTO billing_events (
                    subscription_id, usage_event_id, token_count, 
                    dimension_id, event_timestamp, azure_status, created_at,
                    plan_id, quantity, effective_start_time
                ) VALUES (
                    :subscription_id, :usage_event_id, :token_count,
                    :dimension_id, :event_timestamp, :azure_status, NOW(),
                    :plan_id, :quantity, :effective_start_time
                )
                ON CONFLICT (usage_event_id) DO NOTHING
            """
            
            params = {
                'subscription_id': billing_event_data.get('subscription_id'),
                'usage_event_id': billing_event_data.get('usage_event_id'),
                'token_count': billing_event_data.get('token_count', 0),
                'dimension_id': billing_event_data.get('dimension_id', 'output_tokens'),
                'event_timestamp': billing_event_data.get('event_timestamp'),
                'azure_status': billing_event_data.get('azure_status', 'Accepted'),
                'plan_id': billing_event_data.get('plan_id'),
                'quantity': billing_event_data.get('quantity', 0),
                'effective_start_time': billing_event_data.get('effective_start_time')
            }
            
            self.user_db.execute_query(query, params)
            
            activity.logger.info(f"Billing event stored for subscription {billing_event_data.get('subscription_id')}")
            return True
            
        except Exception as e:
            activity.logger.error(f"Error storing billing event: {e}")
            return False

    @activity.defn
    async def get_subscription_usage_stats(self, subscription_id: str, start_date: str = None, end_date: str = None):
        """
        Get usage statistics for a subscription
        
        Args:
            subscription_id: Azure subscription ID
            start_date: Start date for stats (optional)
            end_date: End date for stats (optional)
            
        Returns:
            dict: Usage statistics or None if failed
        """
        try:
            base_query = """
                SELECT 
                    COUNT(*) as total_events,
                    SUM(output) as total_tokens,
                    MIN(created_at) as first_event,
                    MAX(created_at) as last_event,
                    COUNT(DISTINCT plan_id) as unique_plans,
                    COUNT(DISTINCT dimension) as unique_dimensions
                FROM doctoken 
                WHERE subscription_id = :subscription_id
            """
            
            params = {"subscription_id": subscription_id}
            
            if start_date and end_date:
                base_query += " AND created_at BETWEEN %(start_date)s AND %(end_date)s"
                params.update({"start_date": start_date, "end_date": end_date})
            
            result = self.user_db.execute_query(base_query, params)
            
            if result and len(result) > 0:
                row = result[0]
                stats = {
                    "subscription_id": subscription_id,
                    "total_events": row[0],
                    "total_tokens": row[1] or 0,
                    "first_event": row[2].isoformat() if row[2] else None,
                    "last_event": row[3].isoformat() if row[3] else None,
                    "unique_plans": row[4] or 0,
                    "unique_dimensions": row[5] or 0
                }
                
                activity.logger.info(f"Usage stats retrieved for subscription {subscription_id}")
                return stats
            else:
                return {
                    "subscription_id": subscription_id,
                    "total_events": 0,
                    "total_tokens": 0,
                    "first_event": None,
                    "last_event": None,
                    "unique_plans": 0,
                    "unique_dimensions": 0
                }
                
        except Exception as e:
            activity.logger.error(f"Error getting usage stats: {e}")
            return None

    @activity.defn
    async def get_unreported_usage_count(self):
        """
        Get count of unreported usage events
        
        Returns:
            dict: Count information
        """
        try:
            query = """
                SELECT 
                    COUNT(*) as unreported_count,
                    COUNT(DISTINCT subscription_id) as affected_subscriptions,
                    MIN(created_at) as oldest_unreported,
                    MAX(created_at) as newest_unreported
                FROM doctoken 
                WHERE reported_to_azure = FALSE
                AND plan_id <> 'complieaze_saas_trial_plan'
            """
            
            result = self.user_db.execute_query(query, {})
            
            if result and len(result) > 0:
                row = result[0]
                return {
                    "unreported_count": row[0],
                    "affected_subscriptions": row[1],
                    "oldest_unreported": row[2].isoformat() if row[2] else None,
                    "newest_unreported": row[3].isoformat() if row[3] else None
                }
            
            return {
                "unreported_count": 0,
                "affected_subscriptions": 0,
                "oldest_unreported": None,
                "newest_unreported": None
            }
            
        except Exception as e:
            activity.logger.error(f"Error getting unreported usage count: {e}")
            return {"error": str(e)}


# Standalone utility functions (kept for backward compatibility)
async def get_access_token_standalone(tenant_id: str, client_id: str, client_secret: str) -> Optional[str]:
    """Get Azure AD access token for API authentication (standalone function)"""
    try:
        app = msal.ConfidentialClientApplication(
            client_id,
            authority=f"https://login.microsoftonline.com/{tenant_id}",
            client_credential=client_secret
        )
        scope = ["20e940b3-4c77-4b0b-9a53-9e16a1b010a7/.default"]
        result = app.acquire_token_for_client(scopes=scope)
        return result.get("access_token")
    except Exception as e:
        activity.logger.error(f"Failed to get access token: {str(e)}")
        return None

def create_token_usage_reporter(user_db, access_token: str):
    """
    Create a TokenUsageReporter instance with the updated database interface
    
    Args:
        user_db: Database handler object
        access_token: Azure access token
        
    Returns:
        TokenUsageReporter: Configured reporter instance
    """
    azure_billing = AzureMarketplaceBilling(access_token)
    
    class TokenUsageReporter:
        def __init__(self, db_handler, azure_billing: AzureMarketplaceBilling):
            self.db = db_handler
            self.azure_billing = azure_billing
        
        def aggregate_hourly_usage(self) -> List[Dict]:
            """Aggregate token usage by hour, subscription, plan, and dimension"""
            query = """
            SELECT 
                subscription_id,
                plan_id,
                dimension,
                date_trunc('hour', created_at) as hour_start,
                SUM(output) as total_tokens,
                COUNT(*) as event_count
            FROM doctoken 
            WHERE 
                reported_to_azure = FALSE 
                AND created_at >= NOW() - INTERVAL '24 hours'
                AND plan_id <> 'complieaze_saas_trial_plan'
            GROUP BY 
                subscription_id, 
                plan_id, 
                dimension,
                date_trunc('hour', created_at)
            ORDER BY hour_start DESC
            """
            
            results = self.db.execute_query(query, {})
            
            usage_events = []
            for row in results:
                usage_events.append({
                    'subscription_id': row[0],
                    'plan_id': row[1],
                    'dimension': row[2],
                    'hour_start': row[3].isoformat(),
                    'total_tokens': row[4],
                    'event_count': row[5]
                })
            
            return usage_events
        
        def report_usage_to_azure(self) -> Dict:
            """Report aggregated usage to Azure Marketplace"""
            try:
                usage_data = self.aggregate_hourly_usage()
                
                if not usage_data:
                    activity.logger.info("No unreported usage data found")
                    return {"success": True, "message": "No data to report"}
                
                azure_events = []
                for usage in usage_data:
                    event = UsageEvent(
                        resource_id=usage['subscription_id'],
                        quantity=float(usage['total_tokens']) / 10000.0,
                        dimension=usage['dimension'],
                        effective_start_time=datetime.fromisoformat(usage['hour_start']).isoformat() + 'Z',
                        plan_id=usage['plan_id']
                    )
                    azure_events.append(event)
                
                results = []
                for i in range(0, len(azure_events), 25):
                    batch = azure_events[i:i+25]
                    result = self.azure_billing.emit_batch_usage_events(batch)
                    results.append(result)
                    
                    if result['success']:
                        self._update_reported_status(batch, result['data'])
                
                return {"success": True, "results": results, "usage_data": usage_data}
                
            except Exception as e:
                activity.logger.error(f"Error reporting usage to Azure: {str(e)}")
                return {"success": False, "error": str(e)}
        
        def _update_reported_status(self, events: List[UsageEvent], azure_response: Dict):
            """Update the database with Azure response information"""
            for i, event in enumerate(events):
                if i < len(azure_response.get('result', [])):
                    response_item = azure_response['result'][i]
                    
                    update_query = """
                    UPDATE doctoken 
                    SET 
                        reported_to_azure = TRUE,
                        usage_event_id = :usage_event_id,
                        azure_status = :azure_status,
                        effective_start_time = :effective_start_time
                    WHERE 
                        subscription_id = :subscription_id
                        AND plan_id = :plan_id)
                        AND dimension = :dimension
                        AND date_trunc('hour', created_at) = :hour_start
                        AND reported_to_azure = FALSE
                    """
                    
                    hour_start = datetime.fromisoformat(event.effective_start_time.replace('Z', ''))
                    
                    self.db.execute_query(update_query, {
                        'usage_event_id': response_item.get('usageEventId'),
                        'azure_status': response_item.get('status'),
                        'effective_start_time': event.effective_start_time,
                        'subscription_id': event.resource_id,
                        'plan_id': event.plan_id,
                        'dimension': event.dimension,
                        'hour_start': hour_start.replace(minute=0, second=0, microsecond=0)
                    })
            
            activity.logger.info("Database updated with Azure response")
    
    return TokenUsageReporter(user_db, azure_billing)