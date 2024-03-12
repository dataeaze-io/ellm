# from utils.prompt import CHECKLIST_TEMPLATE
from flask import jsonify
from backend.core.command import DZCommand
from backend.core.application import DZApplication
from dynaconf import Dynaconf


class Checklist(DZCommand):
    """
    Represents a checklist command class.

    This class inherits from DZCommand and provides functionality to generate a checklist based on user input.

    Attributes:
        None

    Methods:
        run: Executes the checklist command.
    """


    def run(self, **kwargs):
        """
        Executes the checklist command.

        Retrieves the user input from the session history and the generator from the keyword arguments.
        Attempts to generate a checklist response based on the user input using a template.
        If successful, formats the response into JSON format.
        If unsuccessful, returns an error message.

        Args:
            **kwargs (dict): Keyword arguments containing session, generator, and potentially other data.

        Returns:
            JSON response: A JSON formatted response containing the generated checklist or an error message.
        """

        session = kwargs["session"]
        user_input=session["history"][0][1]
        generator = kwargs["generator"]
        cfg = kwargs["cfg"]
        try:
            user_input = cfg['TEMPLATES']['CHECKLIST_TEMPLATE'].format(text=user_input)
            res = generator.generate_response(user_input)
            # return res
        except Exception as e: 
            print(e)
            res =  "Sorry you have nothing to convert to checklist"
        
        a = jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": res,
                        }})
        return a
        
    def __init__(self, *args, **kwargs) -> None:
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
        # self.cfg = cfg
        # self.app = app
        super().__init__(*args, **kwargs)
