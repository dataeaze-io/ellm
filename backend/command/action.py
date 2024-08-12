"""module for action command functionality."""
import ast
from datetime import datetime
from typing import Mapping, Optional, Sequence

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

    def convert_date_format(self, date_str):
    # Parse the date string into a datetime object
        if date_str is None:
            return None
        try:
            date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            # Format the datetime object into the desired format
            return date_obj.strftime("%d-%m-%Y")
        except Exception:
            return date_str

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
            self.text_db = kwargs["text_db"]
            cfg = kwargs["cfg"]
            domain = cfg["DOMAIN"]
            # print("actions...",circular_number,context_date,flush=True)


            user_input = kwargs.get("user_input", None)
            # print(user_input, flush=True)
            if user_input and len(user_input) > 1:
                circular_number = " ".join(kwargs["user_input"][1:])
                # circular_number = user_input[1]
                # if len(user_input) > 2:
                #     context_date = user_input[2].replace(".","-").replace("/","-")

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
            # print(5, flush=True)
            print("date:",context_date,flush=True)
            circular_number = circular_number.replace(" ","").strip()
            metadatas = []
            if context_date is not None:
                metadatas =  self.text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_number' = '{circular_number}' AND d.meta->>'date' = '{context_date}';""")
                if len(metadatas) < 1:
                    try:
                        context_date = self.convert_date_format(context_date)
                    except Exception:
                            return jsonify(
                            {
                                "content_type": "DzTextUiComponent",
                                "content": {
                                    "asstresponse": "Only pass a date with the circular number, do not pass anything else.",
                                },
                            },
                        )
                    metadatas =  self.text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_number' = '{circular_number}' AND d.meta->>'date' = '{context_date}';""")
            else:
                metadatas =  self.text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_number' = '{circular_number}';""")

            if len(metadatas) < 1:
                metadatas =  self.text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_subject' = '{circular_number}';""")
            print(metadatas, flush= True)
            print("circular_num:",circular_number,context_date,flush=True)
            # filtered_data = metadata_df[metadata_df["norm_number"] == circular_number]
            # print(6, flush=True)
            # print(metadatas, flush= True)

            rbi_doc_type = metadatas[0]["meta"]["regulator_document_type"]
            if rbi_doc_type.lower() == "circulars":
                print("yes_circular",flush=True)
                document_id = metadatas[0]["meta"]["id"]
                table_cir_number = metadatas[0]["meta"]["table_circular_number"]
                summary = metadatas[0]["meta"]["summary"]
                subject = metadatas[0]["meta"]["subject"]
                action_required = metadatas[0]["meta"]["ActionRequired"]
                if action_required == "[]":
                    action_required = "Not Applicable"
                if isinstance(action_required, str) and action_required.startswith("[") and action_required.endswith("]"):
                    try:
                        action_required = ast.literal_eval(action_required)
                    except Exception:
                        action_required = []
                if isinstance(action_required, list):
                    if len(action_required) < 1:
                        action_required = "Not Applicable"
                    else:
                        action_required = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(action_required))
                previous_deadline = metadatas[0]["meta"]["PreviousDeadline"]
                new_deadline = metadatas[0]["meta"]["NewDeadline"]
                pdf_path = f"https://{domain}/pdf/{document_id!s}"
                # pdf_path = f"http://localhost:5000/pdf/{document_id!s}"
                print("pdf_path",pdf_path,flush=True)
                # action_required = filtered_data["ActionRequired"].values[0]
                # # print(7, flush=True)
                # previous_deadline = filtered_data["PreviousDeadline"].values[0]
                # # print(8, flush=True)
                # new_deadline = filtered_data["NewDeadline"].values[0]
                # print(9, flush=True)
                try:
                    if not (pd.notnull(action_required).any() and action_required != ""):
                        action_required = "No action mentioned"
                except Exception:
                    if not (pd.notnull(action_required) and action_required != ""):
                        action_required = "No action mentioned"

                if not (pd.notnull(previous_deadline) and previous_deadline != ""):
                    previous_deadline = "No Previous Deadline mentioned"

                if not (pd.notnull(new_deadline) and new_deadline != ""):
                    new_deadline = "No New Deadline mentioned"

                return self.response_jsonify(((action_required,previous_deadline,new_deadline, summary, table_cir_number), subject, pdf_path))
            else:
                latest_version = metadatas[0]["meta"].get("latest_version", None)
                if latest_version:
                    metadatas =  self.text_db.execute_query(f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'id' = '{latest_version}';""")
                checklist = metadatas[0]["meta"]["auditor_checklist"]
                document_id = metadatas[0]["meta"]["id"]
                title = metadatas[0]["meta"]["subject"]
                pdf_path = f"https://{domain}/pdf/{document_id!s}"
                # pdf_path = f"http://localhost:5000/pdf/{document_id!s}"

                return self.response_jsonify((checklist, title, pdf_path))
            # else:
            #     return jsonify(
            #         {
            #             "content_type": "DzTextUiComponent",
            #             "content":{"asstresponse": "No action items found"},
            #             },
            #             )

        except KeyError:
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found"},
                        },
                        )
        except Exception as e:
            print(e, flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found [2]"},
                        },
                        )
    def convert_to_html(self, checklist_json):

        if isinstance(checklist_json, list):
            chapter_dict = {}

            # Iterate through the checklist_json and store chapters with the longest checklist
            for chapter in checklist_json:
                if chapter["checklist"]:  # Check if the checklist is not empty
                    chapter_name = chapter["chapter_name"]
                    if chapter_name not in chapter_dict or len(chapter["checklist"]) > len(chapter_dict[chapter_name]["checklist"]):
                        chapter_dict[chapter_name] = chapter

            # Generate HTML content
            html_content = "<html><head><style>"
            html_content += "body { font-family: Arial, sans-serif; }"
            html_content += ".chapter { margin-top: 20px; }"
            html_content += ".chapter h2 { color: #2e6c80; text-align: center; }"
            html_content += ".chapter ul { margin: 0; padding: 0; list-style-type: none; }"
            html_content += ".chapter li { margin: 5px 0; line-height: 1.5;}"
            html_content += "</style></head><body>"

            for chapter_name, chapter in chapter_dict.items():
                html_content += '<div class="chapter">'
                html_content += f"<h2>{chapter_name}</h2><ul>"

                for item in chapter["checklist"]:
                    short_title = item["short_title"]
                    action_item = item["action_item"]
                    html_content += f"<li><strong>{short_title}</strong>: {action_item}</li>"  # <input type="checkbox">

                html_content += "</ul></div>"

            html_content += "</body></html>"

            return html_content
        else:
            action = checklist_json[0]
            deadline = checklist_json[2]
            circu_num = checklist_json[4]
            html_content = "<html><head><style>"
            html_content += "body { font-family: Arial, sans-serif; }"
            html_content += ".chapter { margin-top: 20px; }"
            html_content += ".chapter h2 { color: #2e6c80; text-align: center; }"
            html_content += ".chapter ul { margin: 0; padding: 0; list-style-type: none; }"
            html_content += ".chapter li { white-space: pre-wrap; margin: 5px 0; line-height: 1.5;}"
            html_content += "</style></head><body>"
            html_content += '<div class="chapter">'
            html_content += f"<h2>{circu_num}</h2><ul>"
            html_content += f"<li>{action}</li>"
            html_content += f"<li><strong>Deadline:</strong> {deadline}</li>"
            html_content += "</ul></div>"
            html_content += "</body></html>"

            return html_content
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
        # print(assistant_response, flush=True)
        html_content = self.convert_to_html(assistant_response[0])
        # print("#" * 50, flush=True)
        # print(html_content, flush=True)

        print(type(assistant_response[0]), flush=True)
        if isinstance(assistant_response[0], list):
            json_output = assistant_response[0]
        else:
            json_output = None

        try:
            return jsonify({
                "content_type": "DzAuditorUiComponent",
                "content":{
                    "asstresponse": html_content,
                    "title": assistant_response[1],
                    "pdf_path": assistant_response[2],
                    'json_output': json_output

                    },
                })
        except Exception as e:
            print(e, flush=True)
            jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found"},
                        },
                        )
    # def response_jsonify(self,assistant_response):
    #     """Formats the response data into a JSON format.

    #     Args:
    #     ----
    #         assistant_response (tuple): A tuple containing action,
    #         previous deadline, and new deadline information.

    #     Returns:
    #     -------
    #         JSON response: A JSON formatted response containing action,
    #         previous deadline, and new deadline information.

    #     """
    #     try:
    #         return jsonify({
    #             "content_type": "DzActionUiComponent",
    #             "content":{
    #                 "cir_num":assistant_response[4],
    #                 "summary":assistant_response[3],
    #                 "action": assistant_response[0],
    #                 "prevdeadline": assistant_response[1],
    #                 "newdeadline": assistant_response[2],
    #                 "pdf_path": assistant_response[5],
    #                 },
    #             })
    #     except Exception:
    #         jsonify(
    #                 {
    #                     "content_type": "DzTextUiComponent",
    #                     "content":{"asstresponse": "No action items found"},
    #                     },
    #                     )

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
