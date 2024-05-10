from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request  
from backend.core.issue_tracker import DZIssueTracker

import pickle
import os

class DZGoogletask(DZIssueTracker):
    """
    A class for interfacing with Google Tasks API to manage tasks as issues in an issue tracker system.

    Attributes:
        cfg (dict): Configuration dictionary containing API keys and other parameters.
    """
    
    def __init__(self, cfg):
        """
        Initialize the DZGoogletask object with configuration data.

        Args:
            cfg (dict): Configuration dictionary which should include client ID, project ID, client secret,
            redirect URIs, and refresh token path for Google Tasks API.
        """
        self.cfg = cfg
        self.client_config = {
                                "web": {
                                    "client_id": cfg["GOOGLETASK"]["CLIENT_ID"],
                                    "project_id": cfg["GOOGLETASK"]["PROJECT_ID"],
                                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                                    "token_uri": "https://oauth2.googleapis.com/token",
                                    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                                    "client_secret": cfg["GOOGLETASK"]["CLIENT_SECRET"],
                                    "redirect_uris": [cfg["GOOGLETASK"]["REDIRECT_URI"]]
                                }
                            }
        self.scopes = ['https://www.googleapis.com/auth/tasks']
        self.token_file = cfg["GOOGLETASK"]["REFRESH_TOKEN_PKL"]
        self.creds = None
        self._initialize_creds()
        self.service = build('tasks', 'v1', credentials=self.creds)
    
    def _initialize_creds(self):
        """
        Initialize or refresh the Google API credentials.
        """
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                self.creds = pickle.load(token)
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_config(self.client_config, self.scopes)
                self.creds = flow.run_local_server(port=0)
            with open(self.token_file, 'wb') as token:
                pickle.dump(self.creds, token)

    def create_new_issue(self, **kwargs):
        """
        Create a new task in Google Tasks as an issue.

        Args:
            **kwargs: Arbitrary keyword arguments containing 'title' and 'description' for the task.

        Returns:
            None.
        """
        task_list_id = self.cfg["GOOGLETASK"]['TASK_LIST_ID']
        task = {
            'title': kwargs.get('title'),
            'notes': kwargs.get('description')
        }
        try:
            result_task = self.service.tasks().insert(tasklist=task_list_id, body=task).execute()
            print(f"Created task with ID: {result_task['id']} and title: {result_task['title']}")
        except Exception as e:
            print(f"Error creating task: {str(e)}")