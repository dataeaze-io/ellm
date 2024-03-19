"""module for action command functionality."""
import contextlib
import logging
from typing import Mapping, Sequence

import pandas as pd
from backend.core.command import DZCommand
from flask import jsonify, request


class Action(DZCommand):
    """Represent an action command class.

    This class inherits from DZCommand and provides
        functionality to retrieve and process metadata
    information based on a provided circular number.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the action command.
        response_jsonify: Formats the response data into a JSON format.

    """

    def run(self: "Action", **kwargs:Mapping) -> jsonify:
        """Execute the action command.

        Retrieves the circular number and metadata
            dataframe from the session and keyword arguments.
        Filters the metadata dataframe based on the,
            circular number and extracts relevant information.
        If certain information is missing, it replaces it with default messages.
        Returns the formatted response.

        Args:
        ----
            **kwargs (mapping): Keyword arguments
            containing session and metadata dataframe.

        Returns:
        -------
            JSON response: A JSON formatted response containing action,
            previous deadline, and new deadline information.

        """
        try:
            session = kwargs["session"]
            circular_number = session.get("context_document", None)
            metadata_df = kwargs["metadata_df"]

            with contextlib.suppress(Exception):
                circular_number = request.json["circular_number"]

            if circular_number is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            filtered_data = (metadata_df[metadata_df
                                         ["Circular number"] == circular_number])
            action_required = filtered_data["ActionRequired"].to_numpy[0]
            previous_deadline = filtered_data["PreviousDeadline"].to_numpy()[0]
            new_deadline = filtered_data["NewDeadline"].to_numpy[0]

            if not (pd.notna(action_required) and action_required != ""):
                action_required = "No action mentioned"

            if not (pd.notna(previous_deadline) and previous_deadline != ""):
                previous_deadline = "No Previous Deadline mentioned"

            if not (pd.notna(new_deadline) and new_deadline != ""):
                new_deadline = "No New Deadline mentioned"
            return self.response_jsonify((action_required,
                                          previous_deadline,
                                          new_deadline))

        except KeyError:
            logging.exception("KeyError encountered in action.py run function")
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {"asstresponse": "No action items found"},
            })
        except Exception:
            logging.exception("Unhandled exception in action.py run function")
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {"asstresponse": "No action items found"},
            })

    def response_jsonify(self: "Action",assistant_response: tuple) -> jsonify:
        """Format the response data into a JSON format.

        Args:
        ----
            assistant_response (tuple): A tuple containing action,
            previous deadline, and new deadline information.

        Returns:
        -------
            JSON response: A JSON formatted response containing action,
            previous deadline, and new deadline information.

        """
        try:
            return jsonify({
                "content_type": "DzActionUiComponent",
                "content":{
                    "action": assistant_response[0],
                    "prevdeadline": assistant_response[1],
                    "newdeadline": assistant_response[2],
                    },
                })
        except KeyError:
            jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found"},
                        },
                        )

    def __init__(self: "Action", rule: str,
                 methods: list,
                 *args:Sequence,
                 **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        PParameters
        ----------
        rule (str): The endpoint rule.
        methods (list): The allowed HTTP methods.
        *args: Variable length argument list.
        **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        super().__init__( *args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
