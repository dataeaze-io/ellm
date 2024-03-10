from abc import ABC, abstractmethod
from dynaconf import Dynaconf
from backend.core.application import DZApplication


class DZCommand(ABC):
    """
    Abstract base class for defining command classes.

    This class defines an abstract method 'run' which must be implemented by subclasses.

    Attributes:
        None

    Methods:
        run: Abstract method representing the execution of a command.
    """

    @abstractmethod
    def run(self, **kwargs):
        """
        Abstract method to execute the command.

        This method must be implemented by subclasses to define the behavior of the command.

        Args:
            **kwargs (dict): Keyword arguments containing necessary data for the command execution.

        Returns:
            Any: The result of the command execution, can vary based on the implementation.
        """
        # pass

    @abstractmethod
    def __init__(self, cfg: Dynaconf, app: DZApplication, *args, **kwargs) -> None:
       pass
