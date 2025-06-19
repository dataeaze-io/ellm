"""Module for Help command functionality."""

from typing import Mapping, Sequence

from src.backend.core.command import DZCommand
from flask import jsonify


class Help(DZCommand):
    """Represent a help command class.

    This class inherits from DZCommand and provides
    functionality to retrieve help message.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the help command.

    """

    def run(self: "Help", **kwargs: Mapping) -> jsonify:
        """Execute the help command.

        Returns the help message in JSON format.

        Args:
        ----
            **kwargs (dict): Keyword arguments containing
            necessary data for the command execution.

        Returns:
        -------
            JSON response: A JSON formatted response containing the help message.

        """
        try:
            cfg = kwargs["cfg"]
            help_message = cfg["TEMPLATES"]["HELP_MESSAGE"]
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": help_message,
                    },
                },
            )
        except Exception:

            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "Sorry help command is currently \
                            under development. Please come back later to \
                                see it in action",
                    },
                },
            )

    def __init__(self: "Help", *args: Sequence, **kwargs: Mapping) -> None:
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
