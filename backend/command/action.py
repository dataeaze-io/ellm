from flask import jsonify
from backend.core.command import DZCommand
import pandas as pd
from backend.core.application import DZApplication
from dynaconf import Dynaconf

class Action(DZCommand):
    """
    Represents an action command class.

    This class inherits from DZCommand and provides functionality to retrieve and process metadata
    information based on a provided circular number.

    Attributes:
        None

    Methods:
        run: Executes the action command.
        response_jsonify: Formats the response data into a JSON format.
    """
    def run(self, **kwargs):
        """
        Executes the action command.

        Retrieves the circular number and metadata dataframe from the session and keyword arguments.
        Filters the metadata dataframe based on the circular number and extracts relevant information.
        If certain information is missing, it replaces it with default messages.
        Returns the formatted response.

        Args:
            **kwargs (dict): Keyword arguments containing session and metadata dataframe.

        Returns:
            JSON response: A JSON formatted response containing action, previous deadline, and new deadline information.
        """
        try:
            session = kwargs["session"]
            circular_number = session.get('context_document', None)
            metadata_df = kwargs["metadata_df"]

            if circular_number is None:
                return jsonify({"asstresponse": "Error: No context provided."})

            filtered_data = metadata_df[metadata_df['Circular number'] == circular_number]
            action_required = filtered_data['ActionRequired'].values[0]
            previous_deadline = filtered_data['PreviousDeadline'].values[0]
            new_deadline = filtered_data['NewDeadline'].values[0]

            if not (pd.notnull(action_required) and action_required != ''):
                action_required = "No action mentioned"

            if not (pd.notnull(previous_deadline) and previous_deadline != ''):
                previous_deadline = "No Previous Deadline mentioned"
            
            if not (pd.notnull(new_deadline) and new_deadline != ''):
                new_deadline = "No New Deadline mentioned"

            return self.response_jsonify((action_required,previous_deadline,new_deadline))
        except KeyError as e:
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found"}
                        }
                        )
        except Exception as e:
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found"}
                        }
                        )
    
    def response_jsonify(self,assistant_response):
        """
        Formats the response data into a JSON format.

        Args:
            assistant_response (tuple): A tuple containing action, previous deadline, and new deadline information.

        Returns:
            JSON response: A JSON formatted response containing action, previous deadline, and new deadline information.
        """
        try:
            a = jsonify({
                "content_type": "DzActionUiComponent",
                "content":{
                    "action": assistant_response[0],
                    "prevdeadline": assistant_response[1],
                    "newdeadline": assistant_response[2]
                    }
                })
            return a
        except Exception as e:
            jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found"}
                        }
                        )
            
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
