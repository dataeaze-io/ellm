"""module for action command functionality."""
from typing import Mapping, Sequence

import pandas as pd
from backend.core.command import DZCommand
from flask import jsonify, request
from typing import Optional
from datetime import datetime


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
    def convert_date_format(self, date_str):
    # Parse the date string into a datetime object
        if date_str is None:
            return None
        date_obj = datetime.strptime(date_str, "%d-%m-%Y")      
        # Format the datetime object into the desired format
        new_date_str = date_obj.strftime("%d-%-m-%Y")
        return new_date_str

    def run(self: "Action", context_document: Optional[str] = None, context_date: Optional[str] = None, **kwargs:Mapping) -> jsonify:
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
            # metadata_df = kwargs["metadata_df"]
            text_db = kwargs["text_db"]

            user_input = kwargs.get('user_input', None)
            # print(user_input, flush=True)
            if user_input and len(user_input) > 1:
                # circular_number = " ".join(kwargs["user_input"][1:])
                circular_number = user_input[1]
                if len(user_input) > 2:
                    context_date = user_input[2].replace('.','-').replace('/','-')

            elif context_document:
                circular_number = context_document
                context_date = context_date

            else:
                circular_number = session.get("context_document", None)
                context_date = session.get("context_date", None)
            try:
                # print(4, flush=True)
                circular_number = request.json["context_document"]
                # print(circular_number)
            except Exception:
                pass

            
                # print('rrrrrrrr', kwargs['user_input'], flush=True)
                # print('tttttttt', circular_number, flush=True)

            if circular_number is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            
            # print('yyyyyyyyyyy', kwargs['user_input'], flush=True)
            # print('uuuuuuuuuuu', circular_number, flush=True)
            print('Context Date', context_date, flush=True)
            # print(5, flush=True)
            
            print('Context Date', context_date, flush=True)
            circular_number = circular_number.replace(' ','').strip()
            if context_date is not None:
                try:
                    context_date = self.convert_date_format(context_date).replace('-','.')
                except Exception:
                        return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content": {
                                "asstresponse": "Only pass a date with the circular number, do not pass anything else.",
                            },
                        },
                    )
                metadatas =  text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_number' = '{circular_number}' AND d.meta->>'date' = '{context_date}';""")
            else:
                metadatas =  text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_number' = '{circular_number}';""")
            # filtered_data = metadata_df[metadata_df["norm_number"] == circular_number]
            # print(6, flush=True)
            # print(metadatas, flush= True)
            table_cir_number = metadatas[0]['meta']['table_circular_number']
            summary = metadatas[0]['meta']['summary']
            action_required = metadatas[0]['meta']['ActionRequired']
            previous_deadline = metadatas[0]['meta']['PreviousDeadline']
            new_deadline = metadatas[0]['meta']['NewDeadline']
            # action_required = filtered_data["ActionRequired"].values[0]
            # # print(7, flush=True)
            # previous_deadline = filtered_data["PreviousDeadline"].values[0]
            # # print(8, flush=True)
            # new_deadline = filtered_data["NewDeadline"].values[0]
            # print(9, flush=True)
            try:
                print("trying this first", action_required, flush=True)
                if not (pd.notnull(action_required).any() and action_required != ""):
                    action_required = "No action mentioned"
            except Exception:
                print("That didnt work", flush = True)
                if not (pd.notnull(action_required) and action_required != ""):
                    action_required = "No action mentioned"

            if not (pd.notnull(previous_deadline) and previous_deadline != ""):
                previous_deadline = "No Previous Deadline mentioned"

            if not (pd.notnull(new_deadline) and new_deadline != ""):
                new_deadline = "No New Deadline mentioned"

            return self.response_jsonify((action_required,previous_deadline,new_deadline, summary, table_cir_number))
        except KeyError as e:
            print(e, flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found"},
                        },
                        )
        except Exception as e:
            print("Execpetion", e, flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found [2]"},
                        },
                        )

    def response_jsonify(self,assistant_response):
        """Formats the response data into a JSON format.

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
                    "cir_num":assistant_response[4],
                    "summary":assistant_response[3],
                    "action": assistant_response[0],
                    "prevdeadline": assistant_response[1],
                    "newdeadline": assistant_response[2],
                    },
                })
        except Exception:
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
