from backend.core.issue_tracker import DZIssueTracker
import requests
import msal

class DZMsplanner(DZIssueTracker):
    """
    A class for interfacing with Microsoft Planner API to manage and create tasks in a Planner plan.

    """

    def __init__(self, cfg):
        """
        Initialize the DZMsplanner object with configuration data and Azure AD credentials.

        Args:
            cfg (dict): Configuration dictionary.
        """
        self.cfg = cfg
        self.tenant_id = cfg['MSPLANNER']["TENANT_ID"]
        self.client_id = cfg['MSPLANNER']["CLIENT_ID"]
        self.client_secret = cfg['MSPLANNER']["CLIENT_SECRET"]
        self.authority = f'https://login.microsoftonline.com/{self.tenant_id}'
        self.scope = 'https://graph.microsoft.com/.default'
        self.grant_type = 'client_credentials'
        self.url = f'https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token'
        self.access_token = self._acquire_access_token()

    def _acquire_access_token(self):
        """
        Acquire the access token using MSAL.

        Returns:
            str: The access token.
        """
        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'scope': self.scope,
            'grant_type': self.grant_type
        }
        
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        response = requests.post(self.url, data=data, headers=headers)
        try:
            response.raise_for_status()
            access_token = response.json().get('access_token')
            return access_token
        except requests.exceptions.HTTPError as err:
            print(f'Error: {err}')
            print(f'Response: {response.text}')

    def create_new_issue(self, **kwargs):
        """
        Create a new task in the specified Planner plan.

        Args:
            title (str): The title of the task.
            description (str): The description of the task.

        Returns:
            dict: The JSON response from the API.
        """
        task_url = 'https://graph.microsoft.com/v1.0/planner/tasks'
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        data = {
            "planId": self.cfg['MSPLANNER']['PLAN_ID'],
            "title": kwargs["title"],
            "details": {
                "description": kwargs["description"]
            },
            "assignments": {}
        }
        response = requests.post(task_url, headers=headers, json=data)
        return response.json()
