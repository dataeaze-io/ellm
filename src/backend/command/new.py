"""Module for New command functionality."""

from typing import Mapping, Sequence

from src.backend.core.command import DZCommand
from flask import jsonify


class New(DZCommand):
    """Represents a new command class.

    This class inherits from DZCommand and provides
        functionality to start a new chat session.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the new command.

    """

    def run(self: "New", **kwargs: Mapping) -> jsonify:
        """Execute the new command.

        Resets the chat session history, sets the
        mode to "search", and sets the topic to "global".
        Returns a JSON response indicating the
        start of a new chat session.

        Args:
        ----
            **kwargs (dict): Keyword arguments containing the session data.

        Returns:
        -------
            JSON response: A JSON formatted response
                indicating the start of a new chat session.

        """
        try:
            session = kwargs["session"]
            session["history"] = []
            session["mode"] = "search"
            session["topic"] = "global"
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse":"You have started a new chat in search mode",
                        }})
        except KeyError:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse":"Sorry!! /new command is still \
                            under development please try again later.",
                        }})
        except Exception:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse":"Sorry!! /new command is still under \
                        development please try again later.",
                        }})

    def __init__(self: "New", *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        Args:
        ----
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        Returns:
        -------
            None

        """
        super().__init__(*args, **kwargs)
