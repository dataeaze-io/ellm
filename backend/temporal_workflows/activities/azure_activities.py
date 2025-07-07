import json
import requests
import msal
from temporalio import activity

# @activity.defn
async def get_access_token(tenant_id, client_id, client_secret):
    """
    Get Azure AD access token for API authentication.
    
    Args:
        tenant_id: Azure AD tenant ID
        client_id: Azure AD client ID
        client_secret: Azure AD client secret
        
    Returns:
        str: Access token or None if failed
    """
    app = msal.ConfidentialClientApplication(
        client_id,
        authority=f"https://login.microsoftonline.com/{tenant_id}",
        client_credential=client_secret
    )
    scope = ["20e940b3-4c77-4b0b-9a53-9e16a1b010a7/.default"]
    result = app.acquire_token_for_client(scopes=scope)
    return result.get("access_token")

# @activity.defn
async def resolve_azure_saas_token(token, access_token):
    """
    Resolve Azure Marketplace token to get subscription information.
    
    Args:
        token: The token from URL
        access_token: Azure AD access token
        
    Returns:
        dict: Subscription data or None if failed
    """
    resolve_endpoint = "https://marketplaceapi.microsoft.com/api/saas/subscriptions/resolve?api-version=2018-08-31"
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
    except Exception as e:
        activity.logger.error(f"Error resolving token: {e}")
        return None

@activity.defn
async def get_subscription_details(subscription_id, access_token):
    """
    Get details about a subscription from Azure Marketplace
    
    Args:
        subscription_id: The subscription ID to get details for
        access_token: Access token for Azure API
        
    Returns:
        dict: Subscription details or None if retrieval fails
    """
    details_endpoint = f"https://marketplaceapi.microsoft.com/api/saas/subscriptions/{subscription_id}?api-version=2018-08-31"
    
    headers = {
        "content-type": "application/json",
        "Authorization": f"Bearer {access_token}"
    }
    
    try:
        response = requests.get(details_endpoint, headers=headers)
        response.raise_for_status()
        
        subscription_data = response.json()
        activity.logger.info(f"Subscription details: {json.dumps(subscription_data, indent=2)}")
        
        return subscription_data
    except Exception as e:
        activity.logger.error(f"Error getting subscription details: {e}")
        return None

@activity.defn
async def activate_subscription(subscription_id, access_token, plan_id=None):
    """
    Activate a subscription in Azure Marketplace
    
    Args:
        subscription_id: The subscription ID to activate
        access_token: Access token for Azure API
        plan_id: Plan ID if you need to specify one
        
    Returns:
        bool: True if activation was successful, False otherwise
    """
    activation_endpoint = f"https://marketplaceapi.microsoft.com/api/saas/subscriptions/{subscription_id}/activate?api-version=2018-08-31"
    
    headers = {
        "content-type": "application/json",
        "Authorization": f"Bearer {access_token}"
    }
    
    # Prepare the activation payload
    payload = {}
    if plan_id:
        payload["planId"] = plan_id
    
    try:
        activity.logger.info(f"Activating subscription: {subscription_id}")
        activity.logger.info(f"Request payload: {json.dumps(payload)}")
        
        response = requests.post(
            activation_endpoint, 
            headers=headers,
            json=payload
        )
        
        activity.logger.info(f"Status code: {response.status_code}")
        
        # Check if the activation was successful (202 Accepted is the expected response)
        if response.status_code == 200:
            activity.logger.info("Subscription activation request accepted successfully")
            return True
        else:
            activity.logger.error(f"Error activating subscription: {response.text}")
            return False
    except Exception as e:
        activity.logger.error(f"Exception during activation: {e}")
        return False

@activity.defn
async def list_available_plans(subscription_id, access_token):
    """
    List all available plans for a subscription from Azure Marketplace

    Args:
        subscription_id: The subscription ID
        access_token: Access token for Azure API

    Returns:
        dict: List of available plans or None if retrieval fails
    """
    plans_endpoint = f"https://marketplaceapi.microsoft.com/api/saas/subscriptions/{subscription_id}/listAvailablePlans?api-version=2018-08-31"
    
    headers = {
        "content-type": "application/json",
        "Authorization": f"Bearer {access_token}"
    }

    try:
        response = requests.get(plans_endpoint, headers=headers)
        response.raise_for_status()

        plans_data = response.json()
        activity.logger.info(f"Available plans: {json.dumps(plans_data, indent=2)}")

        return plans_data
    except Exception as e:
        activity.logger.error(f"Error listing available plans: {e}")
        return None

@activity.defn
async def change_plan(subscription_id, plan_id, access_token):
    """
    Change the plan for a subscription in Azure Marketplace

    Args:
        subscription_id: The subscription ID
        plan_id: The new plan ID to change to
        access_token: Access token for Azure API

    Returns:
        dict: Plan change result or None if change fails
    """
    change_plan_endpoint = f"https://marketplaceapi.microsoft.com/api/saas/subscriptions/{subscription_id}/plans?api-version=2018-08-31"
    
    headers = {
        "content-type": "application/json",
        "Authorization": f"Bearer {access_token}"
    }
    
    payload = {
        "planId": plan_id
    }

    try:
        response = requests.patch(change_plan_endpoint, headers=headers, json=payload)
        response.raise_for_status()

        result_data = response.json()
        activity.logger.info(f"Plan change result: {json.dumps(result_data, indent=2)}")

        return result_data
    except Exception as e:
        activity.logger.error(f"Error changing plan: {e}")
        return None