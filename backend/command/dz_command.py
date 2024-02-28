import importlib
from backend.command.search import Search
from backend.command.compliance import Compliance
from backend.command.help import Help
from backend.command.changes import Changes
from backend.command.chat import Chat
from backend.command.checklist import Checklist
from backend.command.new import New
from backend.command.action import Action
from backend.command.references import References
from backend.command.info import Info

class DZCommandHandler():
    """
    Command handler for executing different commands based on the mode.

    This class dynamically loads and initializes the appropriate command class based on the mode provided.

    Attributes:
        mode (str): The mode specifying the type of command to execute.

    Methods:
        __init__: Initializes the command handler with the specified mode.
        run: Executes the command based on the mode.
    """
    
    def __init__(self, mode):
        """
        Initializes the command handler with the specified mode.

        Args:
            mode (str): The mode specifying the type of command to execute.
        """
        try:
            self.mode = str(mode)
            self.command = getattr(importlib.import_module(__name__), self.mode)
            self._driver = self.command()
        except AttributeError as e:
            raise ValueError(f"Invalid mode: {mode}. Mode must correspond to an existing command class.") from e
        except Exception as e:
            raise ValueError(f"Error occurred while initializing command: {e}") from e
              
    def run(self, **kwargs):
        """
        Executes the command based on the mode.

        This method calls the 'run' method of the initialized command class.

        Args:
            **kwargs (dict): Keyword arguments containing necessary data for the command execution.

        Returns:
            Any: The result of the command execution, can vary based on the command.
        """
        try:
            return self._driver.run(**kwargs)
        except Exception as e:
            raise ValueError(f"Error occurred while executing command: {e}") from e
