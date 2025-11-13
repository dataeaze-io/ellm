"""module for action command functionality."""

from datetime import datetime
from typing import Mapping, Optional, Sequence
import re
from src.backend.core.command import DZCommand
from flask import jsonify, request
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.utils.tracer import trace
from src.backend.utils.get_regulators import get_regulators
from src.backend.utils.db_ingestion_status import handle_textdb_failure
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
import copy
logger = logger.bind(phase="application")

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
    
    def clean_checklist(self, checklist_data):
        """
        Clean checklist by removing entries where action_item is empty
        
        Args:
            checklist_data: The checklist data structure containing chapters and checklist items
            
        Returns:
            Cleaned checklist with empty action_item entries removed
        """

        # Create cleaned checklist more efficiently without deep copy
        cleaned_checklist = []

        # Iterate through each chapter in the checklist
        for chapter in checklist_data:
            if 'checklist' in chapter and isinstance(chapter['checklist'], list):
                # Filter out items where action_item is empty list
                filtered_checklist = [
                    item for item in chapter['checklist']
                    if not (isinstance(item.get('action_item'), list) and len(item.get('action_item', [])) == 0)
                ]
                # Only add chapter if it has valid checklist items
                if filtered_checklist:
                    cleaned_chapter = chapter.copy()
                    cleaned_chapter['checklist'] = filtered_checklist
                    cleaned_checklist.append(cleaned_chapter)
            else:
                # Keep chapters without checklist as-is
                cleaned_checklist.append(chapter.copy())

        return cleaned_checklist

    @access_required()
    @trace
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
            regulators = get_regulators(session,cfg = kwargs["cfg"])
            self.text_db = kwargs["text_db"]
            cfg = kwargs["cfg"]
            domain = cfg["DOMAIN"]
            user_input = kwargs.get("user_input", None)
            if user_input and len(user_input) > 1:
                circular_number = " ".join(kwargs["user_input"][1:])
            elif context_document:
                circular_number = context_document
                context_date = context_date

            else:
                circular_number = session.get("context_document", None)
                context_date = session.get("context_date", None)
            try:
                circular_number = request.json["context_document"]
            except Exception:
                pass

            if circular_number is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            
            circular_number = circular_number.replace(" ","").strip()
            metadatas = []

            if context_date is not None:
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
                    query2 = self.build_query('norm_number', circular_number) +"OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%{circular_number}')".format(circular_number=self.sanitize_input(circular_number))+  " AND d.meta->>'date' = '{0}'".format(self.sanitize_input(context_date)) + f"AND regulator IN ('{regulators}');"
                    metadatas =  self.text_db.execute_query(query2)
            else:
                query3 = self.build_query('norm_number', circular_number) +"OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%{circular_number}')".format(circular_number=self.sanitize_input(circular_number))+  f"AND regulator IN ('{regulators}');"
                metadatas =  self.text_db.execute_query(query3)

            if len(metadatas) < 1:
                query4 = self.build_query('norm_subject', circular_number) +"OR REPLACE(d.meta->>'subject', ' ', '') LIKE '%{circular_number}')".format(circular_number=self.sanitize_input(circular_number))+  f"AND regulator IN ('{regulators}');"

                metadatas =  self.text_db.execute_query(query4)

            # Check if we have any results after all queries
            if len(metadatas) < 1:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": f"No document found for circular number: {circular_number}",
                        },
                    },
                )

            # latest_version = metadatas[0]["meta"].get("latest_version", None)
            # print(f"Latest version: {latest_version}", flush=True)
            # if latest_version:
            #     query5 = self.build_query('id', latest_version)
            #     metadatas =  self.text_db.execute_query(query5)
            checklist = metadatas[0]["meta"]["auditor_checklist"]
            document_id = metadatas[0]["meta"]["id"]
            title = metadatas[0]["meta"]["subject"]
            limit_allowed,jsonfied_response = self.audit.audit_access({"document_id":document_id,"subject":title},use_function_name_as_class_name=False)
            if not limit_allowed:
                return jsonfied_response
            checklist_creation_date = metadatas[0]["meta"].get("checklist_timestamp","No Date")
            pdf_path = f"{domain}/pdf/{document_id!s}"

            cleaned_checklist = self.clean_checklist(checklist)

            # Check if checklist is empty after cleaning
            if not cleaned_checklist or all(not chapter.get('checklist', []) for chapter in cleaned_checklist):
                # Clean up before returning
                del metadatas, checklist, cleaned_checklist
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": "No checklist items found for this document.",
                        },
                    },
                )

            # Prepare response and clean up large objects
            response = self.response_jsonify((cleaned_checklist, title, pdf_path, checklist_creation_date, document_id))

            # Clean up large objects after response is prepared
            del metadatas, checklist, cleaned_checklist

            return response
        
        except Exception as e:
            logger.error(f"Exception in action command: {e}", exc_info=True)

            # Properly clean up large variables in exception path
            # Check and clean up only if variables exist
            try:
                if 'metadatas' in dir():
                    del metadatas  # noqa: F821
            except:
                pass
            try:
                if 'checklist' in dir():
                    del checklist  # noqa: F821
            except:
                pass
            try:
                if 'cleaned_checklist' in dir():
                    del cleaned_checklist  # noqa: F821
            except:
                pass

            try:
                session = kwargs["session"]
                cfg = kwargs["cfg"]
                regulators = get_regulators(session,cfg)
                public_regulators = cfg.get("PUBLIC_REGULATORS")
                # Split regulators string by "', '" to get list of regulator names
                regulators_list = regulators.split("', '")
                if any(r.lower() in [p.lower() for p in public_regulators] for r in regulators_list):
                    print("✅ Public regulator detected in exception handler, calling handle_textdb_failure.", flush=True)
                    return handle_textdb_failure(kwargs)
            except Exception as fallback_error:
                logger.error(f"[checklist] Error in fallback handling: {fallback_error}")
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Unable to retrieve checklist at this time. Please try again later."},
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
                result = jsonify({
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
                # Clean up before returning
                del html_content, resp, check_file_query
                return result

            result = jsonify({
                "content_type": "DzAuditorUiComponent",
                "content":{
                    "asstresponse": "Rendered in frontend now",
                    "title": assistant_response[1],
                    "pdf_path": assistant_response[2],
                    'json_output': json_output,
                    'document_id' :assistant_response[4]

                    },
                })
            # Clean up before returning
            del html_content, resp, check_file_query
            return result

        except Exception as e:
            logger.error(f"An error occurred while preparing the response JSON: {e}", exc_info=True)
            # Clean up on exception - only delete if they exist
            try:
                if 'html_content' in dir():
                    del html_content  # noqa: F821
            except:
                pass
            try:
                if 'resp' in dir():
                    del resp  # noqa: F821
            except:
                pass
            try:
                if 'check_file_query' in dir():
                    del check_file_query  # noqa: F821
            except:
                pass
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Unable to retrieve checklist at this time. Please try again later."},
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


