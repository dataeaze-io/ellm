"""Module for Info command functionality."""

from typing import Mapping, Sequence

from flask import jsonify
from tabulate import tabulate

from backend.core.command import DZCommand


class Info(DZCommand):
    """Represent an info command class.

    This class inherits from DZCommand and provides
    functionality to display information.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the info command.

    """

    def run(self: "Info", **kwargs: Mapping) -> jsonify:
        """Execute the info command.

        Retrieves configuration data from keyword arguments
        and formats it into an HTML table using tabulate.
        Prints the HTML table and returns it as a string.

        Args:
        ----
            **kwargs (dict): Keyword arguments containing configuration data.

        Returns:
        -------
            str: An HTML formatted table containing the information.

        """
        try:
            cfg = kwargs["cfg"]

            keys = ["GENERATOR"]
            values = [cfg["GENERATOR"]]
            headers = ["Key", "Value"]
            table_list = []
            for k, v in zip(keys, values):
                table_list.append([k, v])

            tab = tabulate(table_list, headers, tablefmt="html")
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse":tab,
                        }})
        except KeyError:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse":"Sorry info is not available \
                            at this moment. PLease check later",
                        }})
        except Exception:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse":"Sorry info is not available \
                            at this moment. PLease check later",
                        }})

    def __init__(self: "Info", *args: Sequence, **kwargs: Mapping) -> None:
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
