# activities/billing_activities.py

import requests
import toml
import os
import sys
import json
from datetime import datetime, timedelta
import uuid
import logging
from typing import List, Dict, Optional, Any
import psycopg2
from dataclasses import dataclass
import msal
import configparser
from temporalio import activity
from temporalio.client import Client

current_dir = os.path.dirname(os.path.abspath(__file__))
workflows_dir = os.path.join(current_dir, '..', 'workflows')
sys.path.insert(0, workflows_dir)

from subscription_workflow import SubscriptionWorkflow

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
                logger.info(f"Usage event accepted: {response.json()}")
                return {"success": True, "data": response.json()}
            else:
                logger.error(f"Usage event failed: {response.status_code} - {response.text}")
                return {"success": False, "error": response.json()}
                
        except Exception as e:
            logger.error(f"Exception occurred: {str(e)}")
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
                logger.info(f"Batch usage events processed: {response.json()}")
                return {"success": True, "data": response.json()}
            else:
                logger.error(f"Batch usage events failed: {response.status_code} - {response.text}")
                return {"success": False, "error": response.json()}
                
        except Exception as e:
            logger.error(f"Exception occurred: {str(e)}")
            return {"success": False, "error": str(e)}

class TokenUsageReporter:
    def __init__(self, db_connection, azure_billing: AzureMarketplaceBilling):
        self.db = db_connection
        self.azure_billing = azure_billing
    
    def aggregate_hourly_usage(self) -> List[Dict]:
        """Aggregate token usage by hour, subscription, plan, and dimension"""
        cursor = self.db.cursor()
        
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
        GROUP BY 
            subscription_id, 
            plan_id, 
            dimension,
            date_trunc('hour', created_at)
        ORDER BY hour_start DESC
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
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
                logger.info("No unreported usage data found")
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
            logger.error(f"Error reporting usage to Azure: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def _update_reported_status(self, events: List[UsageEvent], azure_response: Dict):
        """Update the database with Azure response information"""
        cursor = self.db.cursor()
        
        for i, event in enumerate(events):
            if i < len(azure_response.get('result', [])):
                response_item = azure_response['result'][i]
                
                update_query = """
                UPDATE doctoken 
                SET 
                    reported_to_azure = TRUE,
                    usage_event_id = %s,
                    azure_status = %s,
                    effective_start_time = %s
                WHERE 
                    subscription_id = %s 
                    AND plan_id = %s
                    AND dimension = %s
                    AND date_trunc('hour', created_at) = %s
                    AND reported_to_azure = FALSE
                """
                
                hour_start = datetime.fromisoformat(event.effective_start_time.replace('Z', ''))
                
                cursor.execute(update_query, (
                    response_item.get('usageEventId'),
                    response_item.get('status'),
                    event.effective_start_time,
                    event.resource_id,
                    event.plan_id,
                    event.dimension,
                    hour_start.replace(minute=0, second=0, microsecond=0)
                ))
        
        self.db.commit()
        logger.info("Database updated with Azure response")

# Configuration and Database utilities
def load_config(config_path='../temporal_config.toml'):
    """Load configuration from file"""
    import os
    import toml
    
    # Get absolute path to avoid working directory issues
    if not os.path.isabs(config_path):
        # Get the directory where this file is located
        current_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(current_dir, config_path)
    

    #config = configparser.ConfigParser()
    config = toml.load(config_path)
    print("Config : ", config["DB_NAME"], flush=True)
    return config

def get_db_connection(config):
    """Get PostgreSQL database connection"""
    try:
        connection = psycopg2.connect(
            database=config['TEXT_DB_NAME'],
            user=config['DB_USER'],
            password=config['DB_PASSWORD'],
            host=config['DB_HOST'],
            port=config['DB_PORT']
        )
        logger.info("Database connection established")
        return connection
    except Exception as e:
        logger.error(f"Database connection failed: {str(e)}")
        raise

# Temporal Activities
@activity.defn
async def get_access_token(tenant_id: str, client_id: str, client_secret: str) -> Optional[str]:
    """Get Azure AD access token for API authentication"""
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
        logger.error(f"Failed to get access token: {str(e)}")
        return None

@activity.defn
async def process_and_send_usage_events(access_token: str) -> Dict[str, Any]:
    """Process usage events and send them to Azure"""
    try:
        azure_billing = AzureMarketplaceBilling(access_token)
        
        config = load_config()
        db = get_db_connection(config)
        
        reporter = TokenUsageReporter(db, azure_billing)
        result = reporter.report_usage_to_azure()
        
        db.close()
        
        if result.get("success"):
            usage_events = []
            for usage in result.get("usage_data", []):
                usage_events.append({
                    "subscription_id": usage["subscription_id"],
                    "plan_id": usage["plan_id"],
                    "total_tokens": usage["total_tokens"],
                    "hour_start": usage["hour_start"],
                    "event_count": usage["event_count"],
                    "usage_event_id": None,
                    "azure_status": "Accepted"
                })
            
            logger.info(f"Successfully processed {len(usage_events)} usage events")
            return {
                "success": True,
                "usage_events": usage_events,
                "azure_results": result.get("results", [])
            }
        else:
            logger.error(f"Failed to send usage events: {result.get('error')}")
            return {"success": False, "error": result.get("error")}
            
    except Exception as e:
        logger.error(f"Error in process_and_send_usage_events: {str(e)}")
        return {"success": False, "error": str(e)}

async def get_temporal_client():
    """Get a Temporal client instance."""
    return await Client.connect("localhost:7233")

@activity.defn
async def signal_subscription_workflow(subscription_id: str, billing_event_data: Dict[str, Any]):
    """Signal a specific subscription workflow about usage billing"""
    try:
        
        
        client = await get_temporal_client()
        
        workflow_handle = client.get_workflow_handle(
            workflow_id=subscription_id,        )
        
        await workflow_handle.signal(
            "process_usage_billing_event",
            billing_event_data
        )
        
        logger.info(f"Successfully signaled subscription workflow {subscription_id}")
        
    except Exception as e:
        logger.error(f"Failed to signal subscription workflow {subscription_id}: {str(e)}")
        raise

load_config()