"""module for action command functionality."""

from datetime import datetime
from typing import Mapping, Optional, Sequence
import re


from backend.core.command import DZCommand
from flask import jsonify, request
from backend.non_functional_block.rbac.access_required import access_required
from backend.license_manager.billing_spike_guard import BillingSpikeException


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
    base_query = "SELECT d.meta FROM docmeta d WHERE (d.meta->>'{field}' = '{value}'"

    def sanitize_input(self, value: str) -> str:
        """Sanitize user input to prevent SQL injection."""
        # Escape single quotes and other potentially dangerous characters
        return re.sub(r"(['\"\\])", r"\\\1", value)

    def build_query(self, field: str, value: str) -> str:
        """Build SQL query with sanitized input."""
        sanitized_value = self.sanitize_input(value)
        return self.base_query.format(field=field, value=sanitized_value)
    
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

    @access_required()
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
            if session is None:
                regulator_list = ["rbi"]
                regulators = "', '".join(regulator_list)
            else:
                if "topics" not in session:
                    session["topics"] = None
                    regulator_list = ["rbi"]
                    regulators = "', '".join(regulator_list)
                else:
                    regulator_list = session["topics"]
                    if regulator_list is None or len(regulator_list) == 0 :
                        regulator_list = ["rbi"]
                        regulators = "', '".join(regulator_list)
                    else:
                        if len(regulator_list) > 1:
                            regulator_list.sort()
                            regulator_list = [ i.replace(" ","_").lower() for i in regulator_list]
                            regulators = "', '".join(regulator_list)
                        else:
                            regulator_list = [ i.replace(" ","_").lower() for i in regulator_list]
                            regulators = "', '".join(regulator_list)
            # metadata_df = kwargs["metadata_df"]
            self.text_db = kwargs["text_db"]
            cfg = kwargs["cfg"]
            domain = cfg["DOMAIN"]
            # self.audit = kwargs["audit"]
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

            if circular_number is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            
            circular_number = circular_number.replace(" ","").strip()
            metadatas = []

            if context_date is not None:
                # query = f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_number' = '{circular_number}' AND d.meta->>'date' = '{context_date}'; """
                # query1 = query1.format(circular_number=circular_number,context_date=context_date)
                query1 = self.build_query('norm_number', circular_number) +"OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%{circular_number}')".format(circular_number=self.sanitize_input(circular_number))+ " AND d.meta->>'date' = '{0}'".format(self.sanitize_input(context_date)) + f"AND regulator IN ('{regulators}');"
                metadatas =  self.text_db.execute_query(query1)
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
                    # query2 = f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_number' = '{circular_number}' AND d.meta->>'date' = '{context_date}';"""
                    # query2 = query2.format(circular_number=circular_number,context_date=context_date)
                    query2 = self.build_query('norm_number', circular_number) +"OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%{circular_number}')".format(circular_number=self.sanitize_input(circular_number))+  " AND d.meta->>'date' = '{0}'".format(self.sanitize_input(context_date)) + f"AND regulator IN ('{regulators}');"
                    metadatas =  self.text_db.execute_query(query2)
            else:
                # query3 = query3.format(circular_number=circular_number)
                query3 = self.build_query('norm_number', circular_number) +"OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%{circular_number}')".format(circular_number=self.sanitize_input(circular_number))+  f"AND regulator IN ('{regulators}');"
                # query3 = f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_number' = '{circular_number}';"""
                metadatas =  self.text_db.execute_query(query3)

            if len(metadatas) < 1:
                # query4 = f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'norm_subject' = '{circular_number}';"""
                # query4 = query4.format(circular_number=circular_number)
                query4 = self.build_query('norm_subject', circular_number) +"OR REPLACE(d.meta->>'subject', ' ', '') LIKE '%{circular_number}')".format(circular_number=self.sanitize_input(circular_number))+  f"AND regulator IN ('{regulators}');"

                metadatas =  self.text_db.execute_query(query4)
            # print(metadatas, flush=True)
            # rbi_doc_type = metadatas[0]["meta"]["regulator_document_type"]
            # if rbi_doc_type.lower() == "circulars":
            #     document_id = metadatas[0]["meta"]["id"]
            #     table_cir_number = metadatas[0]["meta"]["table_circular_number"]
            #     summary = metadatas[0]["meta"]["summary"]
            #     subject = metadatas[0]["meta"]["subject"]
            #     action_required = metadatas[0]["meta"]["ActionRequired"]
            #     if action_required == "[]":
            #         action_required = "Not Applicable"
            #     if isinstance(action_required, str) and action_required.startswith("[") and action_required.endswith("]"):
            #         try:
            #             action_required = ast.literal_eval(action_required)
            #         except Exception:
            #             action_required = []
            #     if isinstance(action_required, list):
            #         if len(action_required) < 1:
            #             action_required = "Not Applicable"
            #         else:
            #             action_required = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(action_required))
            #     previous_deadline = metadatas[0]["meta"]["PreviousDeadline"]
            #     new_deadline = metadatas[0]["meta"]["NewDeadline"]
            #     pdf_path = f"{domain}/pdf/{document_id!s}"
            #     try:
            #         if not (pd.notnull(action_required).any() and action_required != ""):
            #             action_required = "No action mentioned"
            #     except Exception:
            #         if not (pd.notnull(action_required) and action_required != ""):
            #             action_required = "No action mentioned"

            #     if not (pd.notnull(previous_deadline) and previous_deadline != ""):
            #         previous_deadline = "No Previous Deadline mentioned"

            #     if not (pd.notnull(new_deadline) and new_deadline != ""):
            #         new_deadline = "No New Deadline mentioned"

            #     return self.response_jsonify(((action_required,previous_deadline,new_deadline, summary, table_cir_number), subject, pdf_path))
            # else:
            latest_version = metadatas[0]["meta"].get("latest_version", None)
            if latest_version:
                # query5 = f"""SELECT d.meta FROM docmeta d WHERE d.meta->>'id' = '{latest_version}';"""
                # query5 = query5.format(latest_version=latest_version)
                query5 = self.build_query('id', latest_version)
                metadatas =  self.text_db.execute_query(query5)
            checklist = metadatas[0]["meta"]["auditor_checklist"]
            document_id = metadatas[0]["meta"]["id"]
            title = metadatas[0]["meta"]["subject"]
            audit_result = self.audit.audit_access({"document_id":document_id,"subject":title},use_function_name_as_class_name=False)
            print("audit result.........",audit_result,flush=True)
            # If access not allowed, return early
            if not audit_result:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": "Usage limit exceeded. Upgrade your plan ."
                        },
                    }
                )
            checklist_creation_date = metadatas[0]["meta"].get("checklist_timestamp","No Date")
            pdf_path = f"{domain}/pdf/{document_id!s}"

            return self.response_jsonify((checklist, title, pdf_path, checklist_creation_date, document_id))
            # else:
            #     return jsonify(
            #         {
            #             "content_type": "DzTextUiComponent",
            #             "content":{"asstresponse": "No action items found"},
            #             },
            #             )

        except BillingSpikeException as e:
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {
                    "asstresponse": str(e),
                }
            }) 
            
        except KeyError:
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No action items found"},
                        },
                        )
        except Exception:
            print("Error", flush=True)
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
            all_empty = all(not chapter["checklist"] for chapter in chapter_dict.values())

            if all_empty:
                # Display message if no checklists are available in any chapter
                html_content += "<h3>No checklist items generated</h3>"
            else:
                for chapter_name, chapter in chapter_dict.items():
                    html_content += '<div class="chapter">'
                    html_content += f"<h2>{chapter_name.upper()}</h2><ul>"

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
        html_content = self.convert_to_html(assistant_response[0])


        if isinstance(assistant_response[0], list):
            json_output = {"checklist":assistant_response[0],
                        "checklist_date":assistant_response[3]}
        else:
            json_output = None
        doc_id = assistant_response[4]
        check_file_query = f"SELECT meta FROM docmeta where id ='{doc_id}';"
        resp = self.text_db.execute_query(check_file_query)

        try:
            if resp[0].get('meta', {}).get('upload_type', '').lower() in ['rcm', 'excel']:
                upload_type = 'excel'
                return jsonify({
                    "content_type": "DzAuditorUiComponent",
                    "content":{
                        "asstresponse": html_content,
                        "title": assistant_response[1],
                        "pdf_path": assistant_response[2],
                        'json_output': json_output,
                        'document_id' :assistant_response[4],
                        'upload_type':upload_type

                        },
                    })
            return jsonify({
                "content_type": "DzAuditorUiComponent",
                "content":{
                    "asstresponse": "Rendered in frontend now",
                    "title": assistant_response[1],
                    "pdf_path": assistant_response[2],
                    'json_output': json_output,
                    'document_id' :assistant_response[4]

                    },
                })
        except Exception:
            print("Error", flush=True)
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
        self.audit = kwargs["audit"]
        self.text_db = kwargs["text_db"]
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)

