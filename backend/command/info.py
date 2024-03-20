from backend.core.command import DZCommand
from flask import jsonify
from tabulate import tabulate


class Info(DZCommand):
    """Represents an info command class.

    This class inherits from DZCommand and provides functionality to display information.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the info command.

    """

    def run(self, **kwargs):
        """Executes the info command.

        Retrieves configuration data from keyword arguments and formats it into an HTML table using tabulate.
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
            # print(tab,flush=True)
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse":tab,
                        }})
            # return tab
        except KeyError:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse":"Sorry info is not available at this moment. PLease check later",
                        }})
        except Exception:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse":"Sorry info is not available at this moment. PLease check later",
                        }})

    def __init__(self, *args, **kwargs) -> None:
        """Initializes a new instance of the Changes class.

        Parameters
        ----------
        - cfg (Dynaconf): The configuration object.
        - app (DZApplication): The application object.
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        # self.cfg = cfg
        # self.app = app
        super().__init__(*args, **kwargs)
