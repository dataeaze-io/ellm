from backend.core.issue_tracker import DZIssueTracker

from atlassian import Jira

class DZJira(DZIssueTracker,Jira):
    """
    A class that extends both DZIssueTracker and Jira to handle issue tracking within Jira.
    
    This class provides an interface for creating and managing issues in a Jira environment, utilizing
    functionalities from both the custom DZIssueTracker and the official Jira API client.
    """
    
    def __init__(self, *args, **kwargs) -> None:
        """
        Initialize the DZJira object with the given arguments which are passed to the parent classes.
        
        Args:
            *args: Variable length argument list to be passed to the parent initializers.
            **kwargs: Arbitrary keyword arguments to be passed to the parent initializers.
        """
        super().__init__(*args, **kwargs)

    def create_new_issue(self, **kwargs):
        """
        Create a new issue in Jira with the provided details.
        
        Args:
            **kwargs: Keyword arguments containing details of the issue to be created. Expected keys are:
                - project_key: The key of the project under which the issue will be created.
                - summary: A brief summary of the issue.
                - description: A detailed description of the issue.
                - issue_type_name: The name of the issue type (e.g., 'Bug', 'Task').
                
        Raises:
            Exception: An error is printed if the issue creation fails.
        """
        try:
            self.issue_create(
                fields={
                    'project': {'key': kwargs['project_key']},
                    'summary': kwargs['summary'],
                    'description': kwargs['description'],
                    'issuetype': {'name': kwargs['issue_type_name']},
                }
            )
        except Exception as e:
            print(f"Error creating issue: {str(e)}")

