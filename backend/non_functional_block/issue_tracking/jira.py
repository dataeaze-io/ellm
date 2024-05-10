from backend.core.issue_tracker import DZIssueTracker

from atlassian import Jira

class DZJira(DZIssueTracker, Jira):
    """
    A class for interfacing with the JIRA API to manage and create issues in a JIRA project.
    
    Inherits from:
        DZIssueTracker: A base class for issue tracking functionalities.
        Jira: A class from the 'atlassian' Python module that interfaces with JIRA.

    Attributes:
        cfg (dict): Configuration dictionary containing JIRA connection details and project settings.
    """
    
    def __init__(self, cfg, *args, **kwargs) -> None:
        """
        Initialize the DZJira object with configuration data for connecting to JIRA.

        Args:
            cfg (dict): Configuration dictionary which should include JIRA URL, username, API token,
                        and project settings such as project key and issue type.
            *args: Variable length argument list for the superclass.
            **kwargs: Arbitrary keyword arguments for the superclass.
        """

        self.cfg = cfg
        self.url=cfg['JIRA']['URL']
        self.username=cfg['JIRA']['USERNAME']
        self.password= cfg['JIRA_KEY']['API_TOKEN']
        super().__init__(url=self.url, username=self.username, password=self.password, *args, **kwargs)

    def create_new_issue(self, **kwargs):
        """
        Create a new issue in the JIRA project.

        Args:
            **kwargs: Arbitrary keyword arguments containing 'title' and 'description' for the issue.

        Returns:
            None. Outputs to the console if an error occurs during issue creation.
        """

        try:
            self.issue_create(
                fields={
                    'project': {"key":self.cfg['JIRA']['PROJECT_KEY']},
                    'summary': kwargs['title'],
                    'description': kwargs['description'],
                    'issuetype': {"name":self.cfg['JIRA']['ISSUE_TYPE']},
                }
            )
        except Exception as e:
            print(f"Error creating issue: {str(e)}")

