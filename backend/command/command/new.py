from flask import jsonify

from backend.command.core.command import DZCommand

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
