"""Module for Info command functionality."""

import platform
from typing import Mapping, Sequence
from urllib.error import HTTPError

import requests
from flask import jsonify
from tabulate import tabulate

from src.backend.core.command import DZCommand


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

    def get_metadata(self, token, key="instance-type"):
        url = f"http://169.254.169.254/latest/meta-data/{key}"
        headers = {"X-aws-ec2-metadata-token": token}
        try:
            response = requests.get(url, headers=headers)
            # If the response was successful, no Exception will be raised
            response.raise_for_status()

        except HTTPError:
            pass

        except Exception:
            pass

        else:
            # return response.content
            return str(response.content, encoding="utf-8")

    def get_metadata_list(self, lis=None):
        # Fetching token
        if lis is None:
            lis = ["instance-id", "ami-id", "instance-type"]
        token = self.get_token()
        # Fetching metadata
        dic = {}
        for key in lis:
            dic[key] = self.get_metadata(token, key=key)

        return dic

    def get_token(self):
        try:
            response = requests.put(
                "http://169.254.169.254/latest/api/token",
                headers={"X-aws-ec2-metadata-token-ttl-seconds": "21600"},
            )
            # If the response was successful, no Exception will be raised
            response.raise_for_status()
        except HTTPError:
            pass  # Python 3.6
        except Exception:
            pass  # Python 3.6
        else:
            # print('Success!')
            return response.content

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
        cfg = kwargs["cfg"]
        metadata_dic = self.get_metadata_list()
        info = {}
        platform_details = platform.platform()
        info["platform details"] = platform_details
        system_name = platform.system()
        info["system name"] = system_name
        processor_name = platform.processor()
        info["processor name"] = processor_name
        architecture_details = platform.architecture()
        info["architectural detail"] = architecture_details
        keys = [
            "Agent Model Name",
            "Agent Model API",
            "Embedding Model Name",
            "Embedding Model API",
            "VectorDB Name",
            "GraphDB Name",
            "RelationalDB Name",
        ]
        values = [
            cfg["GENERATOR"]["MODEL_ID"],
            cfg["GENERATOR"]["MODEL_API"],
            cfg["EMBEDDING"]["MODEL_ID"],
            cfg["EMBEDDING"]["MODEL_API"],
            cfg["VECTOR"]["VECTOR_STORE_API"],
            cfg["NEPTUNE_GRAPH"]["GRAPH_DATABASE_API"],
            cfg["RDBMS.TEXTDB"]["RDBMS_NAME"],
        ]
        for key, value in info.items():
            keys.append(key)
            values.append(value)
        for key, value in metadata_dic.items():
            keys.append(key)
            values.append(value)
        headers = ["Key", "Value"]
        table_list = []
        for k, v in zip(keys, values):
            table_list.append([k, v])

        tab = tabulate(table_list, headers, tablefmt="html")
        return jsonify(
            {
                "content_type": "DzTextUiComponent",
                "content": {
                    "asstresponse": tab,
                },
            },
        )
        try:
            cfg = kwargs["cfg"]

            keys = ["GENERATOR"]
            values = [cfg["GENERATOR"]]
            headers = ["Key", "Value"]
            table_list = []
            for k, v in zip(keys, values):
                table_list.append([k, v])

            tab = tabulate(table_list, headers, tablefmt="html")
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": tab,
                    },
                },
            )
        except KeyError:
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "Sorry info is not available \
                            at this moment. PLease check later",
                    },
                },
            )
        except Exception:
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "Sorry info is not available \
                            at this moment. PLease check later",
                    },
                },
            )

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
