from backend.core.command import DZCommand
import pandas as pd
from flask import jsonify
from backend.core.application import DZApplication
from dynaconf import Dynaconf

class Compliance(DZCommand):
    """
    Represents a compliance command class.

    This class inherits from DZCommand and provides functionality to retrieve and format compliance data.

    Attributes:
        None

    Methods:
        run: Executes the compliance command.
        response_jsonify: Formats the response data into a JSON format.
    """


    def run(self, **kwargs):
        """
        Executes the compliance command.

        Retrieves metadata dataframe from the keyword arguments, processes it to extract relevant information,
        and formats the data into lists. Then calls the response_jsonify method to format the response.

        Args:
            **kwargs (dict): Keyword arguments containing metadata dataframe.

        Returns:
            JSON response: A JSON formatted response containing compliance data.
        """
        try:
            metadata_df = kwargs["metadata_df"]
            circular_list = []
            date_list = []
            title_list = []
            status_list = []
            deadline_list = []
            recipient_list = []
            sender_list = []
            metadata_df['Date'] = pd.to_datetime(metadata_df['Date'], format='%d-%m-%Y', errors='coerce')#.dt.strftime('%d %b %Y') #.date
            metadata_df = metadata_df.sort_values('Date',ascending=False).reset_index(drop=True)
            latest_rows = metadata_df
            latest_rows['Date'] = latest_rows['Date'].apply(lambda x: x.strftime("%d-%m-%Y"))
            for i in range(len(latest_rows)):
                circular_list.append(latest_rows['Circular number'][i])
                title_list.append(latest_rows['Subject'][i])
                date_list.append(latest_rows['Date'][i])
                deadline_list.append(latest_rows['NewDeadline'][i])
                status_list.append(latest_rows['Status'][i])
                recipient_list.append(latest_rows['recipients'][i])
                sender_list.append(latest_rows['sender'][i])

            response = self.response_jsonify((circular_list, date_list, title_list, deadline_list, status_list, recipient_list, sender_list))
            return response
        except KeyError as e:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstreponse": "No compliance circulars found",
                        }})
        except Exception as e:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstreponse": "No compliance circulars found",
                        }})
    
    def response_jsonify(self, assistant_response):
        """
        Formats the response data into a JSON format.

        Args:
            assistant_response (tuple): A tuple containing lists of compliance data.

        Returns:
            JSON response: A JSON formatted response containing compliance data.
        """
        try:
            a = jsonify({
                "content_type": "DzTableUiComponent",
                "content":{
                    "circular_list" : assistant_response[0],
                    "date_list" : assistant_response[1],
                    "title_list" : assistant_response[2], 
                    "deadline_list" : assistant_response[3],
                    "status_list" : assistant_response[4],
                    "recipient_list": assistant_response[5],
                    "sender_list" : assistant_response[6]
                    }
                    })
            return a
        except Exception as e:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "No compliance circulars found",
                        }})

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
