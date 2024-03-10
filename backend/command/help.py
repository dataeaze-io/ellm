from flask import jsonify
from backend.core.command import DZCommand
from backend.core.application import DZApplication
from dynaconf import Dynaconf

class Help(DZCommand):
    """
    Represents a help command class.

    This class inherits from DZCommand and provides functionality to retrieve help message.

    Attributes:
        None

    Methods:
        run: Executes the help command.
    """

    def run(self, **kwargs):
        """
        Executes the help command.

        Returns the help message in JSON format.

        Args:
            **kwargs (dict): Keyword arguments containing necessary data for the command execution.

        Returns:
            JSON response: A JSON formatted response containing the help message.
        """
        try:
            cfg = kwargs["cfg"]
            help_message = cfg["TEMPLATES"]["HELP_MESSAGE"]
            return jsonify({"asstresponse": help_message})
        except Exception as e:
            return jsonify({"error": f"An error occurred: {e}"})

    def __init__(self, cfg: Dynaconf, app: DZApplication, *args, **kwargs) -> None:
        """
        Initializes a new instance of the Changes class.

        Parameters:
        - cfg (Dynaconf): The configuration object.
        - app (DZApplication): The application object.
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns:
        None
        """
        self.cfg = cfg
        self.app = app
        super().__init__(cfg, app, *args, **kwargs)
