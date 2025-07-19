from flask import request, jsonify
from temporalio.client import Client
from src.backend.temporal_workflows.workflows.subscription_workflow import SubscriptionWorkflow
from src.backend.temporal_workflows.activities.azure_activities import AzureActivities
from src.backend.temporal_workflows.activities.db_activities import DbActivities
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


class LoginFlow:
    def __init__(self, cfg, session, user_db):
        """
        Initialize LoginFlow with dependencies
        
        Args:
            cfg: Configuration object
            session: Flask session object  
            user_db: Database handler object
        """
        self.cfg = cfg
        self.session = session
        self.user_db = user_db
        self.temporal_url = self.cfg["SAAS_DEPLOYMENT"]["TEMPORAL_URL"]

    async def get_temporal_client(self):
        """Get a Temporal client instance."""
        return await Client.connect(self.temporal_url)

    def _get_azure_credentials(self):
        """Get Azure credentials from config"""
        return {
            'consumer_key': self.cfg["AUTHENTICATION"]["MICROSOFT"]["MICROSOFT_CONSUMER_KEY"],
            'consumer_secret': self.cfg["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"],
            'tenant_id': self.cfg["AUTHENTICATION"]["MICROSOFT"]["TENANT_ID"]
        }

    async def validate_subscription(self):
        """
        Validate subscription token and either allow login or start new subscription workflow
        
        Returns:
            bool: True if subscription is valid and user can login, False if new workflow started
        """
        token = request.args.get("token")
        if not token:
            return jsonify({"valid": False, "error": "No token provided"})

        try:
            # Get Azure credentials from config
            credentials = self._get_azure_credentials()
            azure_activities = AzureActivities(cfg=self.cfg)
            # Step 1: Get Azure access token
            
            access_token = await azure_activities.get_access_token()  
            if not access_token:
                logger.bind(phase="saas_manager").error("Failed to get Azure access token")
                return False
                
            # Step 2: Resolve Azure marketplace token
            subscription_data = await azure_activities.resolve_azure_saas_token(
                token=token,
                access_token=access_token
            )
            
            if not subscription_data:
                logger.bind(phase="saas_manager").error("Failed to resolve Azure marketplace token")
                return False
                
            # Extract key data
            subscription_id = subscription_data.get("id")
            self.session["subscription_id"] = subscription_id
            
            if not subscription_id:
                logger.bind(phase="saas_manager").error("No subscription ID found in token data")
                return False
                
            # Step 3: Validate if subscription exists in our database
            db_activities = DbActivities(cfg=self.cfg, user_db = self.user_db )
            is_valid = await db_activities.validate_subscription_exist(subscription_id=subscription_id )
            
            if is_valid:
                logger.bind(phase="saas_manager").info(f"Subscription {subscription_id} already exists in database - allowing login")
                return True
            else:
                logger.bind(phase="saas_manager").info(f"New subscription {subscription_id} detected - starting workflow")
                
                # Connect to Temporal and start new subscription workflow
                client = await self.get_temporal_client()
                
                # Start the separate individual workflow for the new subscription
                workflow_id = f"{subscription_id}"  # Use subscription ID for unique ID
                logger.bind(phase="saas_manager").info(f"Starting subscription workflow with ID: {workflow_id}")
                
                # Execute workflow
                await client.start_workflow(
                    SubscriptionWorkflow.run,
                    args=[
                        token, 
                        credentials['tenant_id'], 
                        credentials['consumer_key'], 
                        credentials['consumer_secret'], 
                        subscription_data, 
                        access_token
                    ],
                    id=workflow_id,
                    task_queue="subscription-task-queue",
                )
                
                logger.bind(phase="saas_manager").info(f"Subscription workflow started for {subscription_id}")
                return False
                
        except Exception as e:
            logger.bind(phase="saas_manager").error(f"Error in subscription validation: {e}")
            return jsonify({"valid": False, "error": str(e)})
