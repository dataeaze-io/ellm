from flask import jsonify

from backend.core.command import DZCommand
from backend.core.application import DZApplication
from dynaconf import Dynaconf

class New(DZCommand):
    """
    Represents a new command class.

    This class inherits from DZCommand and provides functionality to start a new chat session.

    Attributes:
        None

    Methods:
        run: Executes the new command.
    """

    def run(self, **kwargs):
        """
        Executes the new command.

        Resets the chat session history, sets the mode to "search", and sets the topic to "global".
        Returns a JSON response indicating the start of a new chat session.

        Args:
            **kwargs (dict): Keyword arguments containing the session data.

        Returns:
            JSON response: A JSON formatted response indicating the start of a new chat session.
        """
        try:
            session = kwargs["session"]
            session["history"] = []
            print("cleared history")
            session["mode"] = "search"
            session["topic"] = "global"
            return jsonify({"asstresponse": "You have started a new chat with search mode."})
        except KeyError as e:
            return jsonify({"error": f"KeyError: {e}"})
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
