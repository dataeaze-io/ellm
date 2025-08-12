import json
import requests
import msal
from temporalio import activity
from functools import wraps

def azure_api_handler(func):
    """
    Decorator for Azure API calls with common error handling pattern
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            # Execute the function
            response = await func(*args, **kwargs)
            
            # Check if response is a requests.Response object
            if hasattr(response, 'status_code'):
                if response.status_code == 200 or response.status_code == 202:
                    activity.logger.info(f"Azure API call successful for {func.__name__}")
                    return response.json() if hasattr(response, 'json') else True
                else:
                    activity.logger.error(f"Azure API call failed for {func.__name__}: {response.text}")
                    return None
            else:
                return response
                
        except requests.exceptions.RequestException as e:
            activity.logger.error(f"Request exception in {func.__name__}: {str(e)}")
            return None
        except Exception as e:
            activity.logger.error(f"Exception in {func.__name__}: {str(e)}")
            return None
    
    return wrapper


class AzureActivities:
    """Azure Activities class to handle Azure Marketplace API interactions"""
    #make cfg optional and set to none

    def __init__(self, cfg):
        """
        Initialize Azure Activities with configuration
        
        Args:
            cfg: Configuration object containing Azure settings
        """
        self.cfg = cfg
        self.saas_base_url = self.cfg["SAAS_DEPLOYMENT"]["SAAS_BASE_URL"]
        self.azure_base_url = self.cfg["SAAS_DEPLOYMENT"]["MICROSOFT_LOGIN_URL"]
        self.tenant_id = self.cfg["AUTHENTICATION"]["MICROSOFT"]["TENANT_ID"]
        self.client_id = self.cfg["AUTHENTICATION"]["MICROSOFT"]["MICROSOFT_CONSUMER_KEY"]
        self.client_secret = self.cfg["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"]
        self.scope = self.cfg["SAAS_DEPLOYMENT"]["AZURE_MARKETPLACE_SCOPE"]

    @activity.defn
    @azure_api_handler
    async def get_subscription_details(self, subscription_id, access_token):
        """
        Get details about a subscription from Azure Marketplace
        
        Args:
            subscription_id: The subscription ID to get details for
            access_token: Access token for Azure API
            
        Returns:
            dict: Subscription details or None if retrieval fails
        """
        details_endpoint = f"{self.saas_base_url}/{subscription_id}?api-version=2018-08-31"
        
        headers = {
            "content-type": "application/json",
            "Authorization": f"Bearer {access_token}"
        }
        
        response = requests.get(details_endpoint, headers=headers)
        response.raise_for_status()
        
        subscription_data = response.json()
        activity.logger.info(f"Subscription details: {json.dumps(subscription_data, indent=2)}")
        
        return subscription_data

    @activity.defn
    @azure_api_handler
    async def activate_subscription(self, subscription_id, access_token, plan_id=None):
        """
        Activate a subscription in Azure Marketplace
        
        Args:
            subscription_id: The subscription ID to activate
            access_token: Access token for Azure API
            plan_id: Plan ID if you need to specify one
            
        Returns:
            bool: True if activation was successful, False otherwise
        """
        activation_endpoint = f"{self.saas_base_url}/{subscription_id}/activate?api-version=2018-08-31"
        
        headers = {
            "content-type": "application/json",
            "Authorization": f"Bearer {access_token}"
        }
        
        # Prepare the activation payload
        payload = {}
        if plan_id:
            payload["planId"] = plan_id
        
        activity.logger.info(f"Activating subscription: {subscription_id}")
        activity.logger.info(f"Request payload: {json.dumps(payload)}")
        
        response = requests.post(
            activation_endpoint, 
            headers=headers,
            json=payload
        )
        
        activity.logger.info(f"Status code: {response.status_code}")
        
        # Check if the activation was successful (202 Accepted is the expected response)
        if response.status_code == 200 or response.status_code == 202:
            activity.logger.info("Subscription activation request accepted successfully")
            return True
        else:
            activity.error(f"Error activating subscription: {response.text}")
            return False

    @activity.defn
    @azure_api_handler
    async def list_available_plans(self, subscription_id, access_token):
        """
        List all available plans for a subscription from Azure Marketplace

        Args:
            subscription_id: The subscription ID
            access_token: Access token for Azure API

        Returns:
            dict: List of available plans or None if retrieval fails
        """
        plans_endpoint = f"{self.saas_base_url}/{subscription_id}/listAvailablePlans?api-version=2018-08-31"
        
        headers = {
            "content-type": "application/json",
            "Authorization": f"Bearer {access_token}"
        }

        response = requests.get(plans_endpoint, headers=headers)
        response.raise_for_status()

        plans_data = response.json()
        activity.logger.info(f"Available plans: {json.dumps(plans_data, indent=2)}")

        return plans_data

    @activity.defn
    @azure_api_handler
    async def change_plan(self, subscription_id, plan_id, access_token):
        """
        Change the plan for a subscription in Azure Marketplace

        Args:
            subscription_id: The subscription ID
            plan_id: The new plan ID to change to
            access_token: Access token for Azure API

        Returns:
            dict: Plan change result or None if change fails
        """
        change_plan_endpoint = f"{self.saas_base_url}/{subscription_id}/plans?api-version=2018-08-31"
        
        headers = {
            "content-type": "application/json",
            "Authorization": f"Bearer {access_token}"
        }
        
        payload = {
            "planId": plan_id
        }

        response = requests.patch(change_plan_endpoint, headers=headers, json=payload)
        response.raise_for_status()

        result_data = response.json()
        activity.logger.info(f"Plan change result: {json.dumps(result_data, indent=2)}")

        return result_data


    # Standalone utility functions (not activities)
    async def get_access_token(self):
        """
        Get Azure AD access token for API authentication.
        
        Args:
            
        Returns:
            str: Access token or None if failed
        """
        try:
            # Create a ConfidentialClientApplication instance                 
            app = msal.ConfidentialClientApplication(
                self.client_id,
                authority=f"{self.azure_base_url}/{self.tenant_id}",
                client_credential=self.client_secret
            )
            scope = [self.scope]
            result = app.acquire_token_for_client(scopes=scope)
            return result.get("access_token")
        except Exception as e:
            print(f"Error getting access token: {str(e)}")
            return None

    # Standalone utility functions (not activities)
    async def resolve_azure_saas_token(self,token, access_token):
        """
        Resolve Azure Marketplace token to get subscription information.
        
        Args:
            token: The token from URL
            access_token: Azure AD access token
            
        Returns:
            dict: Subscription data or None if failed
        """
        resolve_endpoint = f"{self.saas_base_url}/resolve?api-version=2018-08-31"
        headers = {
            "content-type": "application/json",
            "x-ms-marketplace-token": token,
            "Authorization": f"Bearer {access_token}"
        }
        try:
            response = requests.post(resolve_endpoint, headers=headers)
            response.raise_for_status()
            subscription_data = response.json()
            return subscription_data
        except Exception:
            return None