from flask import Flask, request, jsonify
import os
from temporalio.client import Client
from backend.temporal_workflows.workflows.subscription_workflow import SubscriptionWorkflow
# from workflows.subscription_workflow import SubscriptionWorkflow
from backend.temporal_workflows.activities import azure_activities, db_activities


class LoginFlow:
    def __init__(self,cfg,session,user_db):
        self.cfg = cfg
        self.session = session
        self.user_db = user_db

    async def get_temporal_client(self):
        """Get a Temporal client instance."""
        return await Client.connect("localhost:7233")
    

    async def validate_subscription(self):
        token = request.args.get("token")
        print("request.args", request.args, flush=True)
        print("request.args.get", request.args.get("token"), flush=True)
        print("token", token, flush=True)
        if not token:
            return jsonify({"valid": False, "error": "No token provided"})

        try:
            consumer_key=self.cfg["AUTHENTICATION"]["MICROSOFT"]["MICROSOFT_CONSUMER_KEY"]
            consumer_secret=self.cfg["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"]
            tenant_id=self.cfg["AUTHENTICATION"]["MICROSOFT"]["TENANT_ID"]
            #--------------------------------------------------------------------
            #step 1: Get Azure access token
            access_token = await azure_activities.get_access_token(
                tenant_id=tenant_id,
                client_id=consumer_key,
                client_secret=consumer_secret
            )
            
            if not access_token:
                return False
                
            # Step 2: Resolve Azure marketplace token
            subscription_data = await azure_activities.resolve_azure_saas_token(
                token=token,
                access_token=access_token
            )
            
            if not subscription_data:
                return False
                
            # Extract key data
            subscription_id = subscription_data.get("id")
            self.session["subscription_id"] = subscription_id
            print("session", self.session, flush=True)
            
            if not subscription_id:
                return False
                
            # Step 3: Validate if subscription exists in our database
            is_valid = await db_activities.validate_subscription(
                subscription_id=subscription_id
            )
            print("is_valid", is_valid, flush=True)
            if is_valid:
                print("Subscription already exists in the database.", is_valid)
                return True
            else:
                # Connect to Temporal
                client = await self.get_temporal_client()
                # Start the separate individual workflow for the new subscription
                workflow_id = f"{subscription_id}"  # Use subscription ID for unique ID
                print(f"Starting workflow with ID: {workflow_id}")
                # Execute workflow
                await client.start_workflow(
                    SubscriptionWorkflow.run,
                    args = [token, tenant_id, consumer_key, consumer_secret, subscription_data, access_token],
                    id=workflow_id,
                    task_queue="subscription-task-queue",
                )
                
                return False
        except Exception as e:
            print(f"Error in workflow execution: {e}")
            return jsonify({"valid": False, "error": str(e)})
