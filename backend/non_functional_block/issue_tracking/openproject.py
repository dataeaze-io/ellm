import requests
from backend.core.issue_tracker import DZIssueTracker


class DZOpenproject(DZIssueTracker):
    """Class for interacting with OpenProject issue tracker."""
    
    def __init__(self, cfg, *args, **kwargs) -> None:
        """
        Initialize OpenProject issue tracker instance.

        Args:
            cfg (dict): Configuration containing OpenProject credentials.
                It should have the following keys:
                - 'OPENPROJECT': Dictionary containing OpenProject configurations.
                    - 'URL': URL of the OpenProject instance.
                    - 'USERNAME': Username for authentication.
                    - 'API_TOKEN': API token for authentication.
                    - 'PROJECT_KEY': Key of the project in OpenProject.

            *args: Additional positional arguments.
            **kwargs: Additional keyword arguments.
        """
        self.cfg = cfg
        self.url=cfg['OPENPROJECT']['URL']
        self.username=cfg['OPENPROJECT']['USERNAME']
        self.password= cfg['OPENPROJECT']['API_TOKEN']
        self.project_id = cfg['OPENPROJECT']['PROJECT_KEY']

    def create_new_issue(self, **kwargs):
        """
        Create a new issue in OpenProject.

        Args:
            **kwargs: Arbitrary keyword arguments.
                'title' (str): Title of the issue.
                'description' (str): Description of the issue.
        """
        try:
            headers = {
                'Content-Type': 'application/json'
            }
            title = kwargs["title"]
            description = kwargs["description"]
            project = f"/api/v3/projects/{self.project_id}"
            data = {
                "subject": title,
                "description": {
                    "format": "markdown",
                    "raw": description,
                    "html": ""
                },
                "_links": {
                    "project": {
                        "href": project
                    },
                    "type": {
                        "href": "/api/v3/types/8"
                    }      
                }
            }
            response = requests.post(self.url, headers=headers, auth=(self.username, self.password), json=data)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print("Error:", e)

