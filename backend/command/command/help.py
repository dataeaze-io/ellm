from flask import jsonify
from backend.command.core.command import DZCommand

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
