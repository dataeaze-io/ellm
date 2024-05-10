from abc import ABC, abstractmethod


class DZIssueTracker(ABC):
    """
    An abstract base class that defines a standard interface for issue trackers.

    This class is intended to be subclassed by concrete implementations that interact with
    different issue tracking systems (e.g., JIRA, Google Tasks, etc.).
    """

    @abstractmethod
    def create_new_issue(self, **kwargs):
        """
        Create a new issue in the issue tracker.

        This method must be implemented by subclasses to define how issues are created in the specific
        issue tracking system.

        Args:
            **kwargs: Arbitrary keyword arguments necessary for creating an issue.
        
        Returns:
            None. Should implement the logic to create an issue in the issue tracking system.
        """
