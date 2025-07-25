import asyncio
import json
import hmac
import hashlib
import base64
from typing import Dict, Any,  Callable
from src.backend.temporal_workflows.workflows.subscription_workflow import SubscriptionWorkflow
from temporalio.client import Client
from src.backend.utils.document_db_utils import DocumentDBUtils
from src.backend.core.handler import relationaldb_handler
from src.backend.core.handler import userdb_handler
from flask import Flask, request, jsonify
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class DzAzureWebhookHandler:
    """
    Handler for Azure Marketplace SaaS webhook events.
    
    This class processes webhook notifications from Azure Marketplace about
    subscription-related events such as new subscriptions, plan changes,
    quantity updates, etc.
    """
    
    def __init__(
        self, 
        cfg: Dict[str, Any],
        session: Any = None,  # SQLAlchemy session for database operations
        app: Flask = None,  # Flask app instance for routing
    ):
        """
        Initialize the webhook handler
        
        Args:
            db_url: Database connection URL (e.g., 'sqlite:///webhooks.db')
            webhook_secret: Secret key for webhook signature validation
            tenant_id: Azure AD tenant ID (for SaaS manager)
            client_id: Azure AD client ID (for SaaS manager)
            client_secret: Azure AD client secret (for SaaS manager)
        """
        self.cfg = cfg
        self.app = app
        self.session = session 
        self.text_db = relationaldb_handler(config=self.cfg)
        self.user_db = userdb_handler(config=self.cfg)
        self.db_utils = DocumentDBUtils(self.text_db)
        self.db_url = self.cfg["WEBHOOK"]["DATABASE_URL"]  
        self.webhook_secret = self.cfg["WEBHOOK"]["WEBHOOK_SECRET"]   #generated using : openssl rand -base64 32
        self.temporal_url = self.cfg["SAAS_DEPLOYMENT"]["TEMPORAL_URL"]

        # Event handlers dictionary
        self.event_handlers = {
            'Subscribed': [],
            'Unsubscribed': [],
            'Suspended': [],
            'Reinstated': [],
            'Renewed': [],
            'ChangePlan': [],
            'ChangeQuantity': [],
        }
        self.register_handler('Subscribed', lambda payload: logger.bind(phase="saas_webhook_server").info(f"New subscription! ID: {payload.get('subscriptionId')}"))
        self.register_handler('Unsubscribed', lambda payload: logger.bind(phase="saas_webhook_server").info(f"Subscription ended: {payload.get('subscriptionId')}"))
        self.register_handler('ChangePlan', lambda payload: logger.bind(phase="saas_webhook_server").info(f"Plan changed to {payload.get('planId')} for {payload.get('subscriptionId')}"))
        self.register_handler('ChangeQuantity', lambda payload: logger.bind(phase="saas_webhook_server").info(f"Quantity changed to {payload.get('quantity')} for {payload.get('subscriptionId')}"))
        
        self.register_routes() 

    async def get_temporal_client(self):
        """Get a Temporal client instance."""
        return await Client.connect(self.temporal_url)

    def register_routes(self):
        self.app.route("/webhook", methods=['POST'])(self.webhook_endpoint)

    def register_handler(self, event_type: str, handler_func: Callable[[Dict[str, Any]], None]) -> None:
        """
        Register a handler function for a specific event type
        
        Args:
            event_type: The type of event ('Subscribed', 'Unsubscribed', etc.)
            handler_func: Function to call when this event is received
        """
        if event_type in self.event_handlers:
            self.event_handlers[event_type].append(handler_func)
        else:
            raise ValueError(f"Unknown event type: {event_type}")
    
    def validate_signature(self, payload: bytes, signature: str) -> bool:
        """
        Validate the webhook signature to ensure it's coming from Azure
        
        Args:
            payload: Raw request body
            signature: Signature from the request header
            
        Returns:
            bool: True if signature is valid, False otherwise
        """
        if not self.webhook_secret:
            # Skip validation if no secret is configured
            return True
        
        try:
            # Calculate expected signature
            expected_signature = base64.b64encode(
                hmac.new(
                    self.webhook_secret.encode('utf-8'),
                    payload,
                    hashlib.sha256
                ).digest()
            ).decode('utf-8')
            
            # Constant-time comparison to prevent timing attacks
            return hmac.compare_digest(expected_signature, signature)
        except Exception as e:
            logger.bind(phase="saas_webhook_server").error(f"Signature validation error: {e}")
            return False
    
    def logout_user(self, user_id: str) -> None:
        """
        Log out a user by clearing their session.
        
        Args:
            user_id: The ID of the user to log out
        """
        query = f"""update sessions set is_active = 'f' where user_name = '{user_id}'"""
        self.user_db.execute_query(query, {"user_id": user_id})

    def process_webhook(self, payload: Dict[str, Any], headers: Dict[str, str]) -> Dict[str, Any]:
        """
        Process an incoming webhook request
        
        Args:
            payload: The JSON payload from the webhook
            headers: HTTP headers from the request
            
        Returns:
            Dictionary with status and any error messages
        """
        # Extracting relevant information from the payload
        event_id = payload.get('id', 'unknown')
        user_id = payload.get('subscription', {}).get('beneficiary', {}).get('emailId', 'Unknown')  # Optional user ID if available
        action = payload.get('action', 'Unknown')
        subscription_id = payload.get('subscriptionId', 'unknown')
        
        # Log the incoming webhook
        logger.bind(phase="saas_webhook_server").info(f"Received webhook - Event ID: {event_id}, Action: {action}, Subscription ID: {subscription_id}")
        
        # Store the event in database
        try:
            existing_event = self.db_utils.get_by_filter(self.text_db.WebhookEvent, event_id=event_id)
            if existing_event:
                return {"status": "skipped", "message": "Event already processed"}
            
            # Create new event record
            event_data = self.text_db.WebhookEvent(
                event_id=event_id,
                action=action,
                user_id=user_id,
                subscription_id=subscription_id,
                publisher_id=payload.get('publisherId'),
                offer_id=payload.get('offerId'),
                plan_id=payload.get('planId'),
                quantity=payload.get('quantity'),
                payload=json.dumps(payload),
                status='processed'  # Set initial status here
            )

            self.db_utils.commit_session(event_data)
            
            if action in ('ChangePlan', 'Suspend', 'Unsubscribe'):
                self.logout_user(user_id.lower())
            
            result = {"status": "success", "message": f"Processed {action} event for subscription {subscription_id}"}
        
        except Exception as e:
            result = {"status": "error", "message": str(e)}

        return result
    
    def _trigger_handlers(self, action: str, payload: Dict[str, Any]) -> None:
        """
        Trigger registered handler functions for an event
        
        Args:
            action: The event action type
            payload: The full webhook payload
        """
        # Get handlers for this event type, or use Unknown handlers if not found
        handlers = self.event_handlers.get(action, self.event_handlers['Unknown'])
        
        # Call each registered handler
        for handler in handlers:
            try:
                handler(payload)
            except Exception as e:
                logger.bind(phase="saas_webhook_server").error(f"Error in handler for {action}: {e}")
    

    def webhook_endpoint(self):
        """Endpoint to receive Azure Marketplace webhook notifications"""
        # Get raw data for signature validation
        raw_data = request.get_data()
        signature = request.headers.get('webhookSignature')
        if signature and not self.validate_signature(raw_data, signature):
            return jsonify({"status": "error", "message": "Invalid signature"}), 401
        
        # Process the webhook data
        payload = request.json
        
        if not payload:
            return jsonify({"status": "error", "message": "Empty or invalid payload"}), 400
        
        subscription_id = payload.get('subscriptionId')

        #---------------------------------------------Passing event info to the workflow of subscription id--------------------------------------------
        async def process_signal():
            try:
                client = await self.get_temporal_client()
                handle = client.get_workflow_handle(subscription_id)
                await handle.signal(SubscriptionWorkflow.process_webhook_event, payload)
            except Exception as e:
                logger.bind(phase="saas_webhook_server").error(f"Error sending signal to workflow: {str(e)}")

        asyncio.run(process_signal())
        #----------------------------------------------------------------------------------------------------------------------------------------------

        result = self.process_webhook(payload, request.headers)
        
        if result["status"] == "error":
            return jsonify(result), 500
        
        return jsonify(result), 200


# # Example usage
# if __name__ == "__main__":
#     config_file = "webhook.toml"
#     config = toml.load(config_file)

#     db_url = config["DATABASE_URL"]  
#     webhook_secret = config["WEBHOOK_SECRET"]   #generated using : openssl rand -base64 32
#     tenant_id =config["TENANT_ID"]
#     client_id = config["CLIENT_ID"]
#     client_secret = config["CLIENT_SECRET"]
    
#     # Create the Flask app
#     app = create_webhook_app(
#         db_url=db_url,
#         webhook_secret=webhook_secret,
#         tenant_id=tenant_id,
#         client_id=client_id,
#         client_secret=client_secret
#     )
    
#     # Run the app
#     port = int(os.environ.get('PORT', 8000))
#     app.run(host='0.0.0.0', port=port)