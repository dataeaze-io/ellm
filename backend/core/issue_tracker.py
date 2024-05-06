from abc import ABC, abstractmethod


class DZIssueTracker(ABC):
    """
    Abstract base class for a generic issue tracker system. This class provides
    the template for creating new issues in different issue tracking systems.
    Each subclass should implement the create_new_issue method according to
    the specific requirements and behavior of the target issue tracking system.
    """

    @abstractmethod
    def create_new_issue(self, **kwargs):
        """
        Create a new issue in the issue tracking system.

        This method must be implemented by subclasses to define the actual behavior
        for creating new issues based on the specific attributes provided.

        Parameters:
            **kwargs (dict): A dictionary of keyword arguments that specify the attributes
                             of the issue to be created. The exact keys and values required
                             will depend on the specific issue tracking system being implemented.
        """
