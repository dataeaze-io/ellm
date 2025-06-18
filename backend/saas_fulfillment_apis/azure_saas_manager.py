# azure_saas_manager.py
import requests
import msal
import json
import time
from typing import Dict,  Optional
from flask import jsonify
from sqlalchemy import create_engine
from sqlalchemy import  text

class AzureSaaSManager:
    """
    A comprehensive wrapper for the Azure Marketplace SaaS Fulfillment API
    """
    
    def __init__(self, cfg, session, app, authorization=None ):
        """
        Initialize the Azure SaaS Manager
        
        Args:
            tenant_id: Azure AD tenant ID
            client_id: Application (client) ID
            client_secret: Client secret
        """
        self.cfg = cfg
        self.app = app
        self.session = session
        self._text_db= self.cfg["RDBMS.TEXTDB"]["DATABASE_NAME"]
        self.authorization = authorization
        self.tenant_id=self.cfg["AUTHENTICATION.MICROSOFT"]["TENANT_ID"]
        self.client_id=self.cfg["AUTHENTICATION.MICROSOFT"]["MICROSOFT_CONSUMER_KEY"]
        self.client_secret=self.cfg["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"]
        self.api_version = self.cfg["SAAS_DEPLOYMENT"]["API_VERSION"]
        self.base_url = self.cfg["SAAS_DEPLOYMENT"]["BASE_URL"]
        # self.api_version = "2018-08-31"
        # self.base_url = "https://marketplaceapi.microsoft.com/api/saas"
        self.access_token = None
        self.token_expiry = 0
        self.register_routes()

    def register_routes(self):
        self.app.route("/saas_subscriptions")(self.get_all_subscriptions) 
        #api to get subscription details so pass subscription id to the function

        self.app.route("/get_subscription/<subscription_id>")(self.get_subscription)
        self.app.route("/get_user_token_usage")(self.get_user_token_usage) 
        # self.app.route("/saas_subscriptions/<subscription_id>")(self.get_subscription)
        # self.app.route("/saas_subscriptions")(self.authorization.login_required(self.saas_subscriptions)) 
    
    def _get_access_token(self) -> Optional[str]:
        """
        Get an access token for the Azure Marketplace API or use cached token if still valid
        
        Returns:
            Access token or None if authentication fails
        """
        # Check if we have a valid token already
        current_time = time.time()
        if self.access_token and current_time < self.token_expiry:
            return self.access_token
        
        # Create an MSAL app
        app = msal.ConfidentialClientApplication(
            self.client_id,
            authority=f"https://login.microsoftonline.com/{self.tenant_id}",
            client_credential=self.client_secret
        )
        
        # The scope for the Azure Marketplace API
        scope = ["20e940b3-4c77-4b0b-9a53-9e16a1b010a7/.default"]
        
        # Get a token
        result = app.acquire_token_for_client(scopes=scope)
        
        if "access_token" in result:
            self.access_token = result["access_token"]
            # Set expiry time with a small buffer (5 minutes)
            if "expires_in" in result:
                self.token_expiry = current_time + result["expires_in"] - 300
            return self.access_token
        else:
            print(f"Error getting token: {result.get('error')}")
            print(f"Error description: {result.get('error_description')}")
            return None
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict:
        """
        Make an authenticated request to the Azure Marketplace API
        
        Args:
            method: HTTP method (GET, POST, PATCH, DELETE)
            endpoint: API endpoint (without base URL)
            data: Request payload for POST/PATCH requests
            
        Returns:
            Response data or error information
        """
        # Get a valid access token
        access_token = self._get_access_token()
        if not access_token:
            return {"error": "Failed to get access token"}
        
        # Build the full URL
        url = f"{self.base_url}/{endpoint}"
        if "?" not in url:
            url += f"?api-version={self.api_version}"
        else:
            url += f"&api-version={self.api_version}"
        
        # Setup headers
        headers = {
            "content-type": "application/json",
            "Authorization": f"Bearer {access_token}"
        }
        
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=headers)
            elif method.upper() == "POST":
                response = requests.post(url, headers=headers, json=data if data else {})
            elif method.upper() == "PATCH":
                response = requests.patch(url, headers=headers, json=data if data else {})
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=headers)
            else:
                return {"error": f"Unsupported HTTP method: {method}"}
            
            # Check for successful response
            if response.ok:
                if response.status_code == 204 or not response.text:  # No content
                    return {"status": "success", "status_code": response.status_code}
                try:
                    return response.json()
                except json.JSONDecodeError:
                    return {"status": "success", "status_code": response.status_code, "text": response.text}
            else:
                return {
                    "error": f"API request failed with status code {response.status_code}",
                    "status_code": response.status_code,
                    "details": response.text
                }
        except Exception as e:
            return {"error": f"Exception during API request: {str(e)}"}
    
    # Token Resolution
    def resolve_token(self, token: str) -> Dict:
        """
        Resolve an Azure Marketplace token to get subscription details
        
        Args:
            token: The token from the redirect URL
            
        Returns:
            Subscription details
        """
        # Get a valid access token
        access_token = self._get_access_token()
        if not access_token:
            return {"error": "Failed to get access token"}
        
        # Build the full URL
        url = f"{self.base_url}/subscriptions/resolve?api-version={self.api_version}"
        
        # Setup headers
        headers = {
            "content-type": "application/json",
            "Authorization": f"Bearer {access_token}",
            "x-ms-marketplace-token": token
        }
        
        try:
            response = requests.post(url, headers=headers)
            
            if response.ok:
                return response.json()
            else:
                return {
                    "error": f"Token resolution failed with status code {response.status_code}",
                    "status_code": response.status_code,
                    "details": response.text
                }
        except Exception as e:
            return {"error": f"Exception during token resolution: {str(e)}"}
    
    # Subscription Management
    def get_all_subscriptions(self) -> Dict:
        """
        Get a list of all subscriptions
        
        Returns:
            Dictionary containing the list of subscriptions
        """
        # Get the original subscriptions data
        subscriptions_data = self._make_request("GET", "subscriptions")
        
        # Get token usage for each subscription from the database
        subscription_token_usage = self._get_subscription_token_usage()
        
        # Add token usage to each subscription
        if "subscriptions" in subscriptions_data:
            for subscription in subscriptions_data["subscriptions"]:
                subscription_id = subscription.get("id")
                if subscription_id in subscription_token_usage:
                    # Add the token_usage key to the subscription dictionary
                    subscription["token_usage"] = subscription_token_usage[subscription_id]
                else:
                    # If no usage found, default to 0
                    subscription["token_usage"] = 0
        
        return subscriptions_data
    
    def get_subscription(self, subscription_id: str) -> Dict:
        """
        Get details about a specific subscription
        
        Args:
            subscription_id: The subscription ID to get details for
            
        Returns:
            Subscription details
        """
        subscription_data =  self._make_request("GET", f"subscriptions/{subscription_id}")
        subscription_token_usage = self._get_token_usage(subscription_id)
        subscription_data["token_usage"] = subscription_token_usage.get(subscription_id,0)
        return subscription_data

    def _get_token_usage(self, subscription_id:str) -> Dict[str, int]:
        """
        Query the doctoken table to get total token usage for each subscription
        
        Returns:
            Dictionary mapping subscription IDs to their total token usage
        """
        try:
            db_url = f"postgresql://{self.cfg['RDBMS']['TEXTDB']['USERNAME']}:{self.cfg['RDBMS_PASSWORD']['TEXTDB_PASSWORD']}@{self.cfg['RDBMS']['TEXTDB']['HOST']}:{self.cfg['RDBMS']['TEXTDB']['PORT']}/{self.cfg['RDBMS']['TEXTDB']['DATABASE_NAME']}"
            engine = create_engine(db_url)
            
            sql = text(f"""
                SELECT 
                    subscription_id, 
                    COALESCE(SUM(output), 0) AS total_tokens 
                FROM 
                    doctoken 
                WHERE 
                    subscription_id = '{subscription_id}'
                GROUP BY 
                    subscription_id
            """)
                
            # Execute the query
            with engine.connect() as connection:
                result = connection.execute(sql)
                usage_dict = {
                    str(row[0]): int(row[1]) 
                    for row in result
                }
                
            return usage_dict
            
        except Exception as e:
            # Log the error but don't fail the entire API response
            print(f"Error in get_token_usage : {str(e)}", flush=True)
            import logging
            logging.error(f"Error fetching token usage: {str(e)}")
            return 0
    
    def activate_subscription(self, subscription_id: str, plan_id: Optional[str] = None) -> Dict:
        """
        Activate a subscription in Azure Marketplace
        
        Args:
            subscription_id: The subscription ID to activate
            plan_id: Optional plan ID if you need to specify one
            
        Returns:
            Activation result
        """
        payload = {}
        if plan_id:
            payload["planId"] = plan_id
        
        return self._make_request("POST", f"subscriptions/{subscription_id}/activate", payload)
    
    # Plan Management
    def list_available_plans(self, subscription_id: str) -> Dict:
        """
        List all available plans for a subscription
        
        Args:
            subscription_id: The subscription ID
            
        Returns:
            List of available plans
        """
        return self._make_request("GET", f"subscriptions/{subscription_id}/listAvailablePlans")
    
    def change_plan(self, subscription_id: str, plan_id: str) -> Dict:
        """
        Change the plan of a subscription
        
        Args:
            subscription_id: The subscription ID
            plan_id: The new plan ID
            
        Returns:
            Operation result
        """
        payload = {
            "planId": plan_id
        }
        
        return self._make_request("PATCH", f"subscriptions/{subscription_id}", payload)
    
    # Quantity Management
    def update_quantity(self, subscription_id: str, quantity: int) -> Dict:
        """
        Update the quantity for a subscription
        
        Args:
            subscription_id: The subscription ID
            quantity: The new quantity
            
        Returns:
            Operation result
        """
        payload = {
            "quantity": quantity
        }
        
        return self._make_request("PATCH", f"subscriptions/{subscription_id}", payload)
    
    # Subscription Operations
    def cancel_subscription(self, subscription_id: str) -> Dict:
        """
        Cancel a subscription
        
        Args:
            subscription_id: The subscription ID to cancel
            
        Returns:
            Operation result
        """
        return self._make_request("DELETE", f"subscriptions/{subscription_id}")
    
    # Operations Status Check
    def get_operation_status(self, subscription_id: str, operation_id: str) -> Dict:
        """
        Get the status of an operation
        
        Args:
            subscription_id: The subscription ID
            operation_id: The operation ID to check
            
        Returns:
            Operation status details
        """
        return self._make_request("GET", f"subscriptions/{subscription_id}/operations/{operation_id}")
    
    def list_operations(self, subscription_id: str) -> Dict:
        """
        List all operations for a subscription
        
        Args:
            subscription_id: The subscription ID
            
        Returns:
            List of operations
        """
        return self._make_request("GET", f"subscriptions/{subscription_id}/operations")

    def saas_subscriptions(self) -> None:
        #saas manager has one function to get all the subscriptions implement it here
        #and call the saas manager function
        try:
            result = self.get_all_subscriptions()
            print("result", result, flush=True)
            if "error" in result:
                return jsonify(result), 400
            return jsonify(result)
        except Exception as e:
            print(f"Error in get_all_subscriptions: {str(e)}")
            return jsonify({"error": str(e)}), 500

    def _get_subscription_token_usage(self) -> Dict[str, int]:
        """
        Query the doctoken table to get total token usage for each subscription
        
        Returns:
            Dictionary mapping subscription IDs to their total token usage
        """
        try:
            db_url = f"postgresql://{self.cfg['RDBMS']['TEXTDB']['USERNAME']}:{self.cfg['RDBMS_PASSWORD']['TEXTDB_PASSWORD']}@{self.cfg['RDBMS']['TEXTDB']['HOST']}:{self.cfg['RDBMS']['TEXTDB']['PORT']}/{self.cfg['RDBMS']['TEXTDB']['DATABASE_NAME']}"
            engine = create_engine(db_url)
            
            sql = text("""
                SELECT 
                    subscription_id, 
                    COALESCE(SUM(output), 0) AS total_tokens 
                FROM 
                    doctoken 
                WHERE 
                    subscription_id IS NOT NULL 
                GROUP BY 
                    subscription_id
            """)
                
            # Execute the query
            with engine.connect() as connection:
                result = connection.execute(sql)
                # Convert results to dictionary
                usage_dict = {
                    str(row[0]): int(row[1]) 
                    for row in result
                }
                
            return usage_dict
            
        except Exception as e:
            # Log the error but don't fail the entire API response
            import logging
            logging.error(f"Error fetching token usage: {str(e)}")
            return {}
        
    def get_user_token_usage(self) -> int:
        """
        Get the token usage for a specific user
        
        Returns:
            Dictionary mapping user IDs to their token usage
        """
        # Placeholder for actual implementation
        # This should query the database or API to get user-specific token usage
        try:
            db_url = f"postgresql://{self.cfg['RDBMS']['TEXTDB']['USERNAME']}:{self.cfg['RDBMS_PASSWORD']['TEXTDB_PASSWORD']}@{self.cfg['RDBMS']['TEXTDB']['HOST']}:{self.cfg['RDBMS']['TEXTDB']['PORT']}/{self.cfg['RDBMS']['TEXTDB']['DATABASE_NAME']}"
            engine = create_engine(db_url)
            print("Here....")
            subscription_id = self.session.get("subscription_id")
            # subscription_id = ("",)
            print("subscription_id", subscription_id, flush=True)
            sql = text(f"""
                SELECT 
                    subscription_id, 
                    COALESCE(SUM(output), 0) AS total_tokens 
                FROM 
                    doctoken 
                WHERE 
                    subscription_id = '{subscription_id[0]}'
                GROUP BY 
                    subscription_id
            """)
            # print("sql", sql, flush=True)
            # Execute the query
            with engine.connect() as connection:
                result = connection.execute(sql)
                print("result", result, flush=True)
                count = result.fetchone()  # Move this inside the with block
                total_count = count[1] if count else 0
            
            print("result", total_count, flush=True)
            response = {"token_usage": total_count}
            return response
             
            
        except Exception as e:
            print(f"Error in get_user_token_usage: {str(e)}", flush=True)
            # Log the error but don't fail the entire API response
            import logging
            logging.error(f"Error fetching token usage: {str(e)}")
            return {}
        
# Example usage
if __name__ == "__main__":
    # Replace with your Azure AD tenant ID, client ID, and client secret
    client_id = "<client_id>"
    client_secret = "<client_secret>"
    tenant_id = "<tenant_id>"
    
    saas_manager = AzureSaaSManager(tenant_id, client_id, client_secret)
    
    # Example: Get all subscriptions
    subscriptions = saas_manager.get_all_subscriptions()
    print(subscriptions)
    
    # Example: Get a specific subscription
    subscription_id = "your-subscription-id"
    subscription_details = saas_manager.get_subscription(subscription_id)
    print(subscription_details)