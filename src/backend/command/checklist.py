"""Module for Checklist command functionality."""

from typing import Mapping, Sequence

from flask import jsonify

from src.backend.core.command import DZCommand
from src.backend.license_manager.billing_spike_guard import BillingSpikeException
from src.backend.core.handler import generator_handler


class Checklist(DZCommand):
    """Represent a checklist command class.

    This class inherits from DZCommand and provides
    functionality to generate a checklist based on user input.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the checklist command.

    """

    def run(self: "Checklist", **kwargs: Mapping) -> jsonify:
        """Execute the checklist command.

        Retrieves the user input from the session history
        and the generator from the keyword arguments.
        Attempts to generate a checklist response based
        on the user input using a template.
        If successful, formats the response into JSON format.
        If unsuccessful, returns an error message.

        Args:
        ----
            **kwargs (dict): Keyword arguments containing session,
             generator, and potentially other data.

        Returns:
        -------
            JSON response: A JSON formatted response containing
             the generated checklist or an error message.

        """
        session = kwargs["session"]
        user_input=session["history"][0][1]
        # generator = kwargs["generator"]
        cfg = kwargs["cfg"]
        try:
            user_input = cfg["TEMPLATES"]["CHECKLIST_TEMPLATE"].format(text=user_input)
            res = self.generator.generate_response(user_input)
        except KeyError:
            res =  "Please make sure that you have \
                something to convert into a checklist!!"

        except BillingSpikeException as e:
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {
                    "asstresponse": str(e),
                }
            })
        except KeyError:
            res =  "Please make sure that you have \
                something to convert into a checklist!!"
                 
        return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": res,
                        }})


    def __init__(self: "Checklist", *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        Args:
        ----
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        Returns:
        -------
            None

        """
        self.cfg = kwargs["cfg"]
        self.generator = generator_handler(config=self.cfg, usecase="CHECKLIST_CREATION")
        super().__init__(*args, **kwargs)
