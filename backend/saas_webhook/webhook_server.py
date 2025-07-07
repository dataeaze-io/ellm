import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__) + "/.."))

from sqlalchemy import text

import os
import json
import hmac
import hashlib
import base64
import toml
from typing import Dict, Any, Optional, Callable
from datetime import datetime
from temporal_workflows.workflows.subscription_workflow import SubscriptionWorkflow
from temporalio.client import Client

# For Flask implementation
from flask import Flask, request, jsonify

# For database operations (using SQLAlchemy as an example)
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Create Base class for SQLAlchemy models
Base = declarative_base()  

class WebhookEvent(Base):
    """Model to store webhook events from Azure Marketplace"""
    __tablename__ = 'webhook_events'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String(64), nullable=True)  # Optional user ID if available
    event_id = Column(String(64), unique=True, nullable=False)
    action = Column(String(50), nullable=False)
    subscription_id = Column(String(64), nullable=False)
    publisher_id = Column(String(64), nullable=True)
    offer_id = Column(String(64), nullable=True)
    plan_id = Column(String(64), nullable=True)
    quantity = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20), default='pending')
    payload = Column(Text, nullable=False)  # Store the full JSON payload
    
    def __repr__(self):
        return f"<WebhookEvent(id={self.id}, action={self.action}, subscription_id={self.subscription_id})>"


class AzureWebhookHandler:
    """
    Handler for Azure Marketplace SaaS webhook events.
    
    This class processes webhook notifications from Azure Marketplace about
    subscription-related events such as new subscriptions, plan changes,
    quantity updates, etc.
    """
    
    def __init__(
        self, 
        db_url: str,
        webhook_secret: str = None,
        tenant_id: str = None,
        client_id: str = None, 
        client_secret: str = None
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
        # Database setup
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        
        # Security
        self.webhook_secret = webhook_secret
        
        # Azure SaaS Manager (optional - for automatic handling)
        self.saas_manager = None
        if all([tenant_id, client_id, client_secret]):
            # For testing purposes, we'll just log this without requiring the actual class
            print(f"SaaS Manager would be initialized with tenant_id={tenant_id}")
            # In real implementation, you would do:
            # self.saas_manager = AzureSaaSManager(tenant_id, client_id, client_secret)
        
        # Event handlers dictionary
        self.event_handlers = {
            'Subscribed': [],
            'Unsubscribed': [],
            'Suspended': [],
            'Reinstated': [],
            'Renewed': [],
            'ChangePlan': [],
            'ChangeQuantity': [],
            'Unknown': []  # For any unknown event types
        }
    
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
            print(f"Signature validation error: {e}")
            return False
    
    def logout_user(self, user_id: str) -> None:
        """
        Log out a user by clearing their session.
        
        Args:
            user_id: The ID of the user to log out
        """
        query = f"""update sessions set is_active = 'f' where user_name = '{user_id}'"""
        print(f"Executing query to log out user: {query}")
        session = self.Session()
        session.execute(text(query))
        session.commit()
        print(f"Logging out user {user_id} (this is a placeholder action)")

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
        print(f"Received webhook - Event ID: {event_id}, Action: {action}, Subscription ID: {subscription_id}")
        
        # Store the event in database
        try:
            session = self.Session()
            
            # Check if this event was already processed
            existing_event = session.query(WebhookEvent).filter_by(event_id=event_id).first()
            if existing_event:
                print(f"Event {event_id} already processed. Status: {existing_event.status}")
                session.close()
                return {"status": "skipped", "message": "Event already processed"}
            
            # Create new event record
            new_event = WebhookEvent(
                event_id=event_id,
                action=action,
                user_id=user_id,
                subscription_id=subscription_id,
                publisher_id=payload.get('publisherId'),
                offer_id=payload.get('offerId'),
                plan_id=payload.get('planId'),
                quantity=payload.get('quantity'),
                payload=json.dumps(payload)
            )
            
            session.add(new_event)
            session.commit()
            
            # Process the event with appropriate handlers
            # self._trigger_handlers(action, payload)
            if action in ('ChangePlan','Suspend','Unsubscribe'):
                self.logout_user(user_id.lower())
            # Update status
            new_event.status = 'processed'
            session.commit()
            
            result = {"status": "success", "message": f"Processed {action} event for subscription {subscription_id}"}
        
        except Exception as e:
            print(f"Error processing webhook: {e}")
            if 'session' in locals() and session:
                session.rollback()
            result = {"status": "error", "message": str(e)}
        
        finally:
            if 'session' in locals() and session:
                session.close()
        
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
                print(f"Error in handler for {action}: {e}")
    
    # def get_event_history(
    #     self, 
    #     subscription_id: Optional[str] = None, 
    #     action: Optional[str] = None,
    #     limit: int = 100
    # ) -> List[Dict[str, Any]]:
    #     """
    #     Get event history from the database
        
    #     Args:
    #         subscription_id: Filter by subscription ID (optional)
    #         action: Filter by action type (optional)
    #         limit: Maximum number of events to return
            
    #     Returns:
    #         List of event records as dictionaries
    #     """
    #     session = self.Session()
    #     try:
    #         query = session.query(WebhookEvent)
            
    #         if subscription_id:
    #             query = query.filter(WebhookEvent.subscription_id == subscription_id)
            
    #         if action:
    #             query = query.filter(WebhookEvent.action == action)
            
    #         query = query.order_by(WebhookEvent.timestamp.desc()).limit(limit)
            
    #         events = []
    #         for event in query.all():
    #             event_dict = {
    #                 'id': event.id,
    #                 'event_id': event.event_id,
    #                 'action': event.action,
    #                 'subscription_id': event.subscription_id,
    #                 'publisher_id': event.publisher_id,
    #                 'offer_id': event.offer_id,
    #                 'plan_id': event.plan_id,
    #                 'quantity': event.quantity,
    #                 'timestamp': event.timestamp.isoformat(),
    #                 'status': event.status,
    #                 'payload': json.loads(event.payload) if event.payload else {}
    #             }
    #             events.append(event_dict)
            
    #         return events
        
    #     finally:
    #         session.close()

async def get_temporal_client():
    """Get a Temporal client instance."""
    return await Client.connect("localhost:7233")

# Flask webhook implementation
def create_webhook_app(
    db_url: str,
    webhook_secret: Optional[str] = None,
    tenant_id: Optional[str] = None,
    client_id: Optional[str] = None,
    client_secret: Optional[str] = None
) -> Flask:
    """
    Create a Flask application with webhook endpoints
    
    Args:
        db_url: Database connection URL
        webhook_secret: Secret for validating webhooks
        tenant_id: Azure AD tenant ID (optional)
        client_id: Azure AD client ID (optional)
        client_secret: Azure AD client secret (optional)
        
    Returns:
        Flask application
    """
    app = Flask(__name__)
    
    # Initialize webhook handler
    webhook_handler = AzureWebhookHandler(
        db_url=db_url,
        webhook_secret=webhook_secret,
        tenant_id=tenant_id,
        client_id=client_id,
        client_secret=client_secret
    )
    
    # Register example handlers for different events
    webhook_handler.register_handler('Subscribed', lambda payload: print(f"New subscription! ID: {payload.get('subscriptionId')}"))
    webhook_handler.register_handler('Unsubscribed', lambda payload: print(f"Subscription ended: {payload.get('subscriptionId')}"))
    webhook_handler.register_handler('ChangePlan', lambda payload: print(f"Plan changed to {payload.get('planId')} for {payload.get('subscriptionId')}"))
    webhook_handler.register_handler('ChangeQuantity', lambda payload: print(f"Quantity changed to {payload.get('quantity')} for {payload.get('subscriptionId')}"))
    
    @app.route('/webhook', methods=['POST'])
    def webhook_endpoint():
        """Endpoint to receive Azure Marketplace webhook notifications"""
        # Get raw data for signature validation
        raw_data = request.get_data()
        
        # Check signature if webhookSignature header is present
        signature = request.headers.get('webhookSignature')
        if signature and not webhook_handler.validate_signature(raw_data, signature):
            return jsonify({"status": "error", "message": "Invalid signature"}), 401
        
        # Process the webhook data
        payload = request.json
        
        if not payload:
            return jsonify({"status": "error", "message": "Empty or invalid payload"}), 400
        

        subscription_id = payload.get('subscriptionId')
        WebhookEvent = payload.get("action")
        print(f"Received webhook for subscription ID: {subscription_id} with action: {WebhookEvent}")

        #---------------------------------------------Passing event info to the workflow of subscription id--------------------------------------------
        import asyncio
        async def process_signal():
            try:
                client = await get_temporal_client()
                handle = client.get_workflow_handle(subscription_id)
                await handle.signal(SubscriptionWorkflow.process_webhook_event, payload)
            except Exception as e:
                print(f"Error sending signal to workflow: {str(e)}")
        asyncio.run(process_signal())
        #----------------------------------------------------------------------------------------------------------------------------------------------

        result = webhook_handler.process_webhook(payload, request.headers)
        
        if result["status"] == "error":
            return jsonify(result), 500
        
        return jsonify(result), 200
    
    # @app.route('/api/events', methods=['GET'])
    # def list_events():
    #     """Endpoint to list webhook events"""
    #     subscription_id = request.args.get('subscription_id')
    #     action = request.args.get('action')
    #     limit = int(request.args.get('limit', 100))
        
    #     events = webhook_handler.get_event_history(
    #         subscription_id=subscription_id,
    #         action=action,
    #         limit=limit
    #     )
        
    #     return jsonify({"events": events})
    
    # @app.route('/api/health', methods=['GET'])
    # def health_check():
    #     """Health check endpoint"""
    #     return jsonify({"status": "healthy", "timestamp": datetime.utcnow().isoformat()})
    
    return app


# Example usage
if __name__ == "__main__":
    # Environment variables (should be properly set in production)
    config_file = "webhook.toml"
    # Load the config file
    config = toml.load(config_file)

    db_url = config["DATABASE_URL"]  # e.g., 'sqlite:///webhooks.db'
    webhook_secret = config["WEBHOOK_SECRET"]   #generated using : openssl rand -base64 32
    tenant_id =config["TENANT_ID"]
    client_id = config["CLIENT_ID"]
    client_secret = config["CLIENT_SECRET"]
    
    # Create the Flask app
    app = create_webhook_app(
        db_url=db_url,
        webhook_secret=webhook_secret,
        tenant_id=tenant_id,
        client_id=client_id,
        client_secret=client_secret
    )
    
    # Define custom handlers as needed
    # Example: Add custom logic for subscription events
    
    # Run the app
    port = int(os.environ.get('PORT', 8000))
    app.run(host='0.0.0.0', port=port)