import contextlib
import json
from datetime import datetime
from typing import Mapping, Optional, Sequence
import re

import pdfplumber
from flask import jsonify, request
from langchain.prompts.prompt import PromptTemplate

from backend.core.command import DZCommand

# from backend.domain.complieaze import DzComplieaze as application
CIRC1_TEXT_QUERY = "SELECT text from doctext where id= '{start_node}'"
circ2_text_query = "SELECT text from doctext where id= '{end_node}'"
circ2_num_tokens_query = "SELECT meta from docmeta where id= '{end_node}'"
                
class Changes(DZCommand):
    """A class representing a command to retrieve changes made to circular documents."""

    def get_citations(self, cfg, response_json, text_db):
        # pdf_folder_path = cfg["DATA"]["RBI_PDFS_PATH"]
        curr_name = response_json["name"]
        curr_norm_name = response_json["norm_name"]
        curr_date = response_json["date"]
        try:
            curr_date = self.convert_date_format(curr_date)
        except Exception:
            curr_date = None
        if curr_date is None:
            result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{curr_norm_name}';")
        else:
            result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{curr_norm_name}' AND d.meta->>'date' = '{curr_date}';")
        if len(result) < 1:
            if curr_date is None:
                result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}';")
            else:
                result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}' AND d.meta->>'date' = '{curr_date}';")
            if len(result) < 1:
                result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}';")
        # pdf_paths = [
        #         os.path.join(pdf_folder_path, str(i['id']) + ".pdf") for i in result
        #     ]
        # save_paths = [
        #         os.path.join("/tmp", str(uuid.uuid4()) + ".pdf") for i in result
        #     ]
        # print(pdf_paths, flush=True)
        # for ind in range(len(pdf_paths)):
        #     doc = fitz.open(pdf_paths[ind])
        #     doc.save(save_paths[ind], garbage=4, deflate=True, clean=True)
        # file_names = [os.path.basename(i) for i in save_paths]
        domain = cfg['DOMAIN']
        return [
                f"https://{domain}/pdf/{i['id']!s}"
                # f"http://localhost:5000/pdf/{i['id']!s}"
                for i in result
            ]

    def convert_date_format(self, date_str):
    # Parse the date string into a datetime object
        if date_str is None:
            return None
        try:
            date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            # Format the datetime object into the desired format
            return date_obj.strftime("%d-%-m-%Y")
        except Exception:
            return date_str

    def run(self: "Changes", context_document: Optional[str] = None, context_date: Optional[str] = None, **kwargs: Mapping):
        """Execute the command to retrieve changes made to circular documents.

        Args:
        ----
        context_document (Optional[str], optional): The normalized name
        of the circular document to use as context.
            Defaults to None. If not provided, the function attempts to
            retrieve the context document from the session.
        **kwargs: Arbitrary keyword arguments. Expected to contain
        'graph_db' and 'session'.

        Returns:
        -------
        JSON response containing information about changes made to circular documents.

        """
        with contextlib.suppress(Exception):
            context_document = request.json["context_document"]
        try:
            session = kwargs["session"]
            self.text_db = kwargs["text_db"]
            cfg = kwargs["cfg"]
            domain = cfg.get('DOMAIN')


            user_input = kwargs.get("user_input", None)
            if user_input and len(user_input) > 1:
                context = " ".join(kwargs["user_input"][1:])
                context = user_input[1]
                if len(user_input) > 2:
                    context_date = user_input[2].replace(".","-").replace("/","-")

            elif context_document:
                context = context_document
                context_date = context_date
            else:
                context = session.get("context_document", None)
                context_date = session.get("context_date", None)
            context = context.replace(" ", "").strip()
            if context is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            result_json = {
                "circular": [],
                "referredDocuments": [],
                "relationship": "makes changes to",
            }
            if context_date is None:
                print("Date is not provided", flush=True)
                cypher_query = f"""
                    MATCH (c {{norm_number: '{context}'}})
                    MATCH (c)-[d:makes_changes_to]->(n)
                    RETURN c.circular_number AS CircularName, c.date AS CurrDate, c.subject AS CircularSubject, 
                        c.norm_number as NormName, c.id as document_id,
                        n.circular_number AS Name, n.date AS Date, n.norm_number as ChangeNormName, n.id as ChangedDocumentId,
                        d.explanation as Explanation,
                        n.subject AS ReferredSubject, labels(n) AS NodeLabels;
                """
            else:
                print("Date is provided", flush=True)
                cypher_query = f"""
                    MATCH (c {{norm_number: '{context}', date: '{context_date}'}})
                    MATCH (c)-[d:makes_changes_to]->(n)
                    RETURN c.circular_number AS CircularName, c.date AS CurrDate, c.subject AS CircularSubject, 
                        c.norm_number as NormName, c.id as document_id,
                        n.circular_number AS Name, n.date AS Date, n.norm_number as ChangeNormName, n.id as ChangedDocumentId,
                        d.explanation as Explanation,
                        n.subject AS ReferredSubject, labels(n) AS NodeLabels;
                """

            # Execute the query
            result = self.graph_db.run_query(cypher_query)
            print(f"GraphDB query executed: {result}", flush=True)

            # Handle case where no results are found
            if len(result) < 1:
                try:
                    context_date = self.convert_date_format(context_date)
                except Exception:
                    return jsonify({
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": "Only pass a date with the circular number, do not pass anything else.",
                        },
                    })

                # Re-execute the query with the formatted date
                cypher_query = f"""
                    MATCH (c {{norm_number: '{context}', date: '{context_date}'}})
                    MATCH (c)-[d:makes_changes_to]->(n)
                    RETURN c.circular_number AS CircularName, c.date AS CurrDate, c.subject AS CircularSubject, 
                        c.norm_number as NormName, c.id as document_id,
                        n.circular_number AS Name, n.date AS Date, n.norm_number as ChangeNormName, n.id as ChangedDocumentId,
                        d.explanation as Explanation,
                        n.subject AS ReferredSubject, labels(n) AS NodeLabels;
                """
                result = self.graph_db.run_query(cypher_query)
                print(f"Re-executed query result: {result}", flush=True)

            # Process the results
            if len(result) >= 1:
                print("Results found", flush=True)
                for record in result:
                    Explanation = (
                        record["Explanation"] if record["Explanation"] else "Explanation not provided"
                    )
                    referred_subject = (
                        record["ReferredSubject"] if record["ReferredSubject"] else "No alternative title"
                    )
                    
                    document_id = record.get("document_id", "")
                    cur_path = f"{domain}/pdf/{document_id!s}" if document_id else None
                    
                    current_document = {
                        "name": record["CircularName"],
                        "date": record["CurrDate"],
                        "norm_name": record["NormName"],
                        "CurrSubject": record["CircularSubject"],
                        "path": cur_path,
                    }
                    
                    change_doc_id = record.get("ChangedDocumentId", "")
                    change_path = f"{domain}/pdf/{change_doc_id!s}" if change_doc_id else None
                    if record["ChangeNormName"] is not None:
                        change_norm_number = record["ChangeNormName"]
                    else:
                        change_norm_number = record["Name"]
                    change_documents = {
                        "name": record["Name"],
                        "date": record["Date"],
                        "explanation": Explanation,
                        "norm_name": change_norm_number,
                        "ReferredSubject": referred_subject,
                        "Nodelabel": record["NodeLabels"],
                        "path": change_path,
                    }
                    
                    result_json["referredDocuments"].append(change_documents)
                
                result_json["circular"].append(current_document)
                result = json.dumps(result_json)
                print(f"Final result: {result}", flush=True)

                return jsonify(
                    {
                        "content_type":"DzChangesUiComponent",
                        "content": {"asstresponse":result},
                    },
                    )
            else:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No changes found [1]"},
                        },
                        )
        except KeyError:
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No changes found [2]"},
                                                })
        except Exception:
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No changes found [3]"},
                        },
                        )

    def __init__(self: "Changes", rule=None, methods=None, *args: Sequence, **kwargs: Mapping) -> None:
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
        #

        """
        self.cfg = kwargs.get("cfg")

        super().__init__(*args, **kwargs)

        self.graph_db = kwargs.get("graph_db")
        self.generator = kwargs.get("generator")
        self.text_db = kwargs.get("text_db")
        with contextlib.suppress(Exception):
            self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
        # pass
        
    def escape_string(self: "Changes",value):
        # Simple escaping function to replace potentially dangerous characters
        return re.sub(r"(['\"\\])", r"\\\1", value)


    # def explanation(self: "Changes"):
    #     """Handle the explanation route.

    #     Args:
    #     ----
    #         None

    #     Returns:
    #     -------
    #         None

    #     """
    #     # Add your implementation here
    #     circ1_text = " "
    #     circ2_text = " "
    #     data = request.json
    #     start_node = data.get("startNode")
    #     end_node = data.get("endNode")
    #     start_node_date = data.get("startNodeDate")
    #     end_node_date = data.get("endNodeDate")
    #     explain_query = f"""
    #     match (c:CIRCULAR {{normalized_name:"{start_node}"}})-
    #     [r:makes_changes_to]-> (c2:CIRCULAR
    #     {{normalized_name: "{end_node}"}})
    #     return r.explanation_final as Explanation
    # """
    #     try:
    #         data = self.graph_db.run_query(explain_query)
    #         try:
    #             return_data = data[0]["Explanation"]  # graph database lookup
    #             # print("return Data", return_data, flush=True)
    #             if return_data is None:
    #                 msg = "return_data is None"
    #                 raise Exception(msg)
    #             else:
    #                 return jsonify(return_data)
    #         except Exception:
    #             try:
    #                 start_date = self.convert_date_format(start_node_date)
    #             except Exception:
    #                 start_date = None
    #             if start_date is None:
    #                 query = f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{start_node}';"
    #                 formatted_query = query.format(start_node=start_node)
    #                 start_result = self.text_db.execute_query()
    #             else:
    #                 query = f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{start_node}' AND d.meta->>'date' = '{start_date}';"
    #                 formatted_query = query.format(start_node=start_node,start_date=start_date)
    #                 start_result = self.text_db.execute_query()
    #             if len(start_result) < 1:
    #                 if start_date is None:
    #                     query = f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{start_node}';"
    #                     formatted_query = query.format(start_node=start_node)
    #                     start_result = self.text_db.execute_query()
    #                 else:
    #                     query = f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{start_node}' AND d.meta->>'date' = '{start_date}';"
    #                     formatted_query1 = query.format(start_node=start_node,start_date=start_date)
    #                     start_result = self.text_db.execute_query(formatted_query1)
    #                 if len(start_result) < 1:
    #                     query = f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{start_node}';"
    #                     formatted_query = query.format(start_node=start_node)
    #                     start_result = self.text_db.execute_query(formatted_query)
    #             try:
    #                 end_date = self.convert_date_format(end_node_date)
    #             except Exception:
    #                 end_date = None
    #             if end_date is None:
    #                 query = f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{end_node}';"
    #                 formatted_query = query.format(end_node=end_node)
    #                 end_result = self.text_db.execute_query(formatted_query)
    #             else:
    #                 query = f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{end_node}' AND d.meta->>'date' = '{end_date}';"
    #                 formatted_query = query.format(end_node=end_node,end_date=end_date)
    #                 end_result = self.text_db.execute_query(formatted_query)
    #             if len(end_result) < 1:
    #                 if end_date is None:
    #                     query =f"SELECT d.id from docmeta d WHERE d.meta->>'norm_subject' = '{end_node}';"
    #                     formatted_query = query.format(end_node=end_node)
    #                     end_result = self.text_db.execute_query(formatted_query)
    #                 else:
    #                     query =f"SELECT d.id from docmeta d WHERE d.meta->>'norm_subject' = '{end_node}' AND d.meta->>'date' = '{end_date}';"
    #                     formatted_query = query.format(end_node=end_node,end_date=end_date)
    #                     end_result = self.text_db.execute_query(formatted_query)
    #                 if len(end_result) < 1: 
    #                     query = f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{end_node}';"
    #                     formatted_query = query.format(end_node=end_node)
    #                     end_result = self.text_db.execute_query()
    #             # path_csv = self.circulars_filename_csv_path
    #             # rbi_all_pdfs = self.circulars_path
    #             # file1_name = (path_csv.loc[path_csv["norm_number"]
    #             #                             == start_node, "File Name"].values[0])
    #             # file2_name = (path_csv.loc[path_csv["norm_number"]
    #             #                             == end_node, "File Name"].values[0])
    #             # file1_name = start_result[0]["id"] + ".pdf"
    #             # file2_name = end_result[0]["id"] + ".pdf"
    #             # print(file1_name, file2_name, flush= True)
    #             # circ1_path = os.path.join(rbi_all_pdfs, file1_name)
    #             # circ2_path = os.path.join(rbi_all_pdfs, file2_name)
    #             # print(circ1_path, circ2_path, flush=True)
    #             # circ1_text = self._read_pdf_file(circ1_path)
    #             # circ2_text = self._read_pdf_file(circ2_path)
    #             # circ1_text_query = f"SELECT text from doctext where id= '{start_node}'"
    #             # circ2_text_query = f"SELECT text from doctext where id= '{end_node}'"
    #             # circ2_num_tokens_query = f"SELECT meta from docmeta where id= '{end_node}'"
    #             formatted_circ1_text_query = circ1_text_query.format(start_node=start_node) 
    #             formatted_circ2_text_query = circ2_text_query.format(end_node=end_node)
    #             formatted_circ2_num_tokens_query = circ2_num_tokens_query.format(end_node=end_node)
    #             circ1_text = self.text_db.execute_query(formatted_circ1_text_query)[0]['text']
    #             circ2_text = self.text_db.execute_query(formatted_circ2_text_query)[0]['text']
    #             circ2_num_tokens = self.text_db.execute_query(formatted_circ2_num_tokens_query)[0]['meta'].get('num_tokens','')
                
    #             if circ2_num_tokens > 5000:
    #                 return jsonify("Context length exceeded")
                
    #             prompt = (PromptTemplate(template=self.cfg["TEMPLATES"]
    #                                         ["EXPLANATION_PROMPT"],
    #                                     input_variables=["circular1","circular2"]))

    #             prompt_str = prompt.format(circular1=circ1_text, circular2=circ2_text)
    #             try:
    #                 explanation_result = self.generator.generate_response(prompt_str)
    #             except Exception:
    #                 return jsonify("Context length exceeded")

    #             if explanation_result == "The was an error extracting the text":
    #                 return jsonify("We encountered an error, please try again.")

    #             # memorisation
    #             # update_query = f"""MATCH (c:CIRCULAR \
    #             #     {{normalized_name:"{start_node}"}})-\
    #             #     [r:makes_changes_to]->(c2:CIRCULAR \
    #             #         {{normalized_name: "{end_node}"}})
    #             # SET r.explanation_final = "{explanation_result}"
    #             # """
    #             # Escaping the user inputs to avoid injection
    #             safe_start_node = escape_string(start_node)
    #             safe_end_node = escape_string(end_node)
    #             safe_explanation_result = escape_string(explanation_result)

    #             # Construct the query string with escaped values
    #             update_query = f"""
    #                 MATCH (c:CIRCULAR {{normalized_name: "{safe_start_node}"}})-
    #                     [r:makes_changes_to]->(c2:CIRCULAR {{normalized_name: "{safe_end_node}"}})
    #                 SET r.explanation_final = "{safe_explanation_result}"
    #             """
    #             self.graph_db.run_query(update_query)

    #             return jsonify(explanation_result)

    #     except Exception as e:
    #         print(e,"Exception",flush=True)
    #         return jsonify("The changed document is not accessible")
    
    def explanation(self: "Changes"):
        """Handle the explanation route.

        Args:
        ----
            None

        Returns:
        -------
            None

        """
        # Add your implementation here
        circ1_text = " "
        circ2_text = " "
        data = request.json
        start_node = data.get("startNode")
        end_node = data.get("endNode")
        start_node_date = data.get("startNodeDate")
        end_node_date = data.get("endNodeDate")
        
        explain_query = """
        MATCH (c:CIRCULAR {normalized_name: $start_node})
        -[r:makes_changes_to]->
        (c2:CIRCULAR {normalized_name: $end_node})
        RETURN r.explanation_final AS Explanation
        """
        try:
            data = self.graph_db.run_query(explain_query, {"start_node": start_node, "end_node": end_node})
            try:
                return_data = data[0]["Explanation"]  # graph database lookup
                if return_data is None:
                    msg = "return_data is None"
                    raise Exception(msg)
                else:
                    return jsonify(return_data)
            except Exception:
                start_date = self.convert_date_format(start_node_date)
                start_query = """
                SELECT d.id FROM docmeta d
                WHERE d.meta->>'norm_number' = %s
                """
                if start_date:
                    start_query += " AND d.meta->>'date' = %s"
                    start_result = self.text_db.execute_query(start_query, [start_node, start_date])
                else:
                    start_result = self.text_db.execute_query(start_query, [start_node])
                
                if len(start_result) < 1:
                    if start_date:
                        start_query = """
                        SELECT d.id FROM docmeta d
                        WHERE d.meta->>'subject' = %s AND d.meta->>'date' = %s
                        """
                        start_result = self.text_db.execute_query(start_query, [start_node, start_date])
                    else:
                        start_query = """
                        SELECT d.id FROM docmeta d
                        WHERE d.meta->>'subject' = %s
                        """
                        start_result = self.text_db.execute_query(start_query, [start_node])
                    
                end_date = self.convert_date_format(end_node_date)
                end_query = """
                SELECT d.id FROM docmeta d
                WHERE d.meta->>'norm_number' = %s
                """
                if end_date:
                    end_query += " AND d.meta->>'date' = %s"
                    end_result = self.text_db.execute_query(end_query, [end_node, end_date])
                else:
                    end_result = self.text_db.execute_query(end_query, [end_node])
                
                if len(end_result) < 1:
                    if end_date:
                        end_query = """
                        SELECT d.id FROM docmeta d
                        WHERE d.meta->>'norm_subject' = %s AND d.meta->>'date' = %s
                        """
                        end_result = self.text_db.execute_query(end_query, [end_node, end_date])
                    else:
                        end_query = """
                        SELECT d.id FROM docmeta d
                        WHERE d.meta->>'subject' = %s
                        """
                        end_result = self.text_db.execute_query(end_query, [end_node])
                
                formatted_circ1_text_query = "SELECT text FROM doctext WHERE id = %s"
                formatted_circ2_text_query = "SELECT text FROM doctext WHERE id = %s"
                formatted_circ2_num_tokens_query = "SELECT meta FROM docmeta WHERE id = %s"
                circ1_text = self.text_db.execute_query(formatted_circ1_text_query, [start_node])[0]['text']
                circ2_text = self.text_db.execute_query(formatted_circ2_text_query, [end_node])[0]['text']
                circ2_num_tokens = self.text_db.execute_query(formatted_circ2_num_tokens_query, [end_node])[0]['meta'].get('num_tokens', '')

                if circ2_num_tokens > 5000:
                    return jsonify("Context length exceeded")
                
                prompt = (PromptTemplate(template=self.cfg["TEMPLATES"]["EXPLANATION_PROMPT"],
                                        input_variables=["circular1", "circular2"]))

                prompt_str = prompt.format(circular1=circ1_text, circular2=circ2_text)
                try:
                    explanation_result = self.generator.generate_response(prompt_str)
                except Exception:
                    return jsonify("Context length exceeded")

                if explanation_result == "The was an error extracting the text":
                    return jsonify("We encountered an error, please try again.")

                # Escaping the user inputs to avoid injection
                safe_start_node = self.escape_string(start_node)
                safe_end_node = self.escape_string(end_node)
                safe_explanation_result = self.escape_string(explanation_result)

                # Construct the query string with escaped values
                update_query = """
                    MATCH (c:CIRCULAR {normalized_name: $start_node})
                    -[r:makes_changes_to]->
                    (c2:CIRCULAR {normalized_name: $end_node})
                    SET r.explanation_final = $explanation_result
                """
                self.graph_db.run_query(update_query, {
                    "start_node": safe_start_node,
                    "end_node": safe_end_node,
                    "explanation_result": safe_explanation_result
                })

                return jsonify(explanation_result)

        except Exception as e:
            print(e, "Exception", flush=True)
            return jsonify("The changed document is not accessible")


    def _read_pdf_file(self: "Changes", file_name):
            """Read the text content from a PDF file.

            Args:
            ----
                file_name (str): The path to the PDF file.

            Returns:
            -------
                str: The extracted text content from the PDF file.

            """
            text = ""
            with pdfplumber.open(file_name) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    text += page_text
            return text


    def _extract_html(self: "Changes", output: str):
        """Extract HTML content from a given output string.

        Args:
        ----
            output (str): The output string to extract HTML content from.

        Returns:
        -------
            str: The extracted HTML content, or an error message if extraction fails.

        """
        start_marker = "```html"
        end_marker = "```"
        start_index = output.lower().find(start_marker)
        if start_index != -1:
            # Adjust the start_index to exclude '```json'
            start_index += len(start_marker)

            # Extract the content from '```json' onwards
            content_after_start = output[start_index:]

            # Find the end of the code block
            end_index = content_after_start.find(end_marker)
            if end_index != -1:
                # Extract the content within the code block
                result_text = content_after_start[:end_index].strip()
                result_text = result_text.replace('"', '\\"')
            else:
                result_text = "There was an error extracting the text"
        else:
            result_text = "There was an error extracting the text"

        return result_text


# import contextlib
# import json
# from datetime import datetime
# from typing import Mapping, Optional, Sequence

# import pdfplumber
# from flask import jsonify, request
# from langchain.prompts.prompt import PromptTemplate

# from backend.core.command import DZCommand

# # from backend.domain.complieaze import DzComplieaze as application

# class Changes(DZCommand):
#     """A class representing a command to retrieve changes made to circular documents."""

#     def get_citations(self, cfg, response_json, text_db):
#         # pdf_folder_path = cfg["DATA"]["RBI_PDFS_PATH"]
#         curr_name = response_json["name"]
#         curr_norm_name = response_json["norm_name"]
#         curr_date = response_json["date"]
#         try:
#             curr_date = self.convert_date_format(curr_date)
#         except Exception:
#             curr_date = None
#         if curr_date is None:
#             result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{curr_norm_name}';")
#         else:
#             result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{curr_norm_name}' AND d.meta->>'date' = '{curr_date}';")
#         if len(result) < 1:
#             if curr_date is None:
#                 result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}';")
#             else:
#                 result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}' AND d.meta->>'date' = '{curr_date}';")
#             if len(result) < 1:
#                 result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}';")
#         # pdf_paths = [
#         #         os.path.join(pdf_folder_path, str(i['id']) + ".pdf") for i in result
#         #     ]
#         # save_paths = [
#         #         os.path.join("/tmp", str(uuid.uuid4()) + ".pdf") for i in result
#         #     ]
#         # print(pdf_paths, flush=True)
#         # for ind in range(len(pdf_paths)):
#         #     doc = fitz.open(pdf_paths[ind])
#         #     doc.save(save_paths[ind], garbage=4, deflate=True, clean=True)
#         # file_names = [os.path.basename(i) for i in save_paths]
#         domain = cfg['DOMAIN']
#         return [
#                 f"https://{domain}/pdf/{i['id']!s}"
#                 # f"http://localhost:5000/pdf/{i['id']!s}"
#                 for i in result
#             ]

#     def convert_date_format(self, date_str):
#     # Parse the date string into a datetime object
#         if date_str is None:
#             return None
#         try:
#             date_obj = datetime.strptime(date_str, "%d-%m-%Y")
#             # Format the datetime object into the desired format
#             return date_obj.strftime("%d-%-m-%Y")
#         except Exception:
#             return date_str

#     def run(self: "Changes", context_document: Optional[str] = None, context_date: Optional[str] = None, **kwargs: Mapping):
#         """Execute the command to retrieve changes made to circular documents.

#         Args:
#         ----
#         context_document (Optional[str], optional): The normalized name
#         of the circular document to use as context.
#             Defaults to None. If not provided, the function attempts to
#             retrieve the context document from the session.
#         **kwargs: Arbitrary keyword arguments. Expected to contain
#         'graph_db' and 'session'.

#         Returns:
#         -------
#         JSON response containing information about changes made to circular documents.

#         """
#         with contextlib.suppress(Exception):
#             context_document = request.json["context_document"]
#         try:
#             session = kwargs["session"]
#             self.text_db = kwargs["text_db"]
#             cfg = kwargs["cfg"]
#             domain = cfg.get('DOMAIN')


#             user_input = kwargs.get("user_input", None)
#             if user_input and len(user_input) > 1:
#                 context = " ".join(kwargs["user_input"][1:])
#                 context = user_input[1]
#                 if len(user_input) > 2:
#                     context_date = user_input[2].replace(".","-").replace("/","-")

#             elif context_document:
#                 context = context_document
#                 context_date = context_date
#             else:
#                 context = session.get("context_document", None)
#                 context_date = session.get("context_date", None)
#             context = context.replace(" ", "").strip()
#             if context is None:
#                 return jsonify({"asstresponse": "Error: No context provided."})
#             result_json = {
#                 "circular": [],
#                 "referredDocuments": [],
#                 "relationship": "makes changes to",
#             }
#             if context_date is None:
#                 print("Date is not provided", flush=True)
#                 cypher_query = f"""
#                     MATCH (c {{norm_number: '{context}'}})
#                     MATCH (c)-[d:makes_changes_to]->(n)
#                     RETURN c.circular_number AS CircularName, c.date AS CurrDate, c.subject AS CircularSubject, 
#                         c.circular_number as NormName, c.id as document_id,
#                         n.circular_number AS Name, n.date AS Date, n.circular_number as ChangeNormName, n.id as ChangedDocumentId,
#                         d.explanation as Explanation,
#                         n.subject AS ReferredSubject, labels(n) AS NodeLabels;
#                 """
#             else:
#                 print("Date is provided", flush=True)
#                 cypher_query = f"""
#                     MATCH (c {{norm_number: '{context}', date: '{context_date}'}})
#                     MATCH (c)-[d:makes_changes_to]->(n)
#                     RETURN c.circular_number AS CircularName, c.date AS CurrDate, c.subject AS CircularSubject, 
#                         c.circular_number as NormName, c.id as document_id,
#                         n.circular_number AS Name, n.date AS Date, n.circular_number as ChangeNormName, n.id as ChangedDocumentId,
#                         d.explanation as Explanation,
#                         n.subject AS ReferredSubject, labels(n) AS NodeLabels;
#                 """

#             # Execute the query
#             result = self.graph_db.run_query(cypher_query)
#             print(f"GraphDB query executed: {result}", flush=True)

#             # Handle case where no results are found
#             if len(result) < 1:
#                 try:
#                     context_date = self.convert_date_format(context_date)
#                 except Exception:
#                     return jsonify({
#                         "content_type": "DzTextUiComponent",
#                         "content": {
#                             "asstresponse": "Only pass a date with the circular number, do not pass anything else.",
#                         },
#                     })

#                 # Re-execute the query with the formatted date
#                 cypher_query = f"""
#                     MATCH (c {{norm_number: '{context}', date: '{context_date}'}})
#                     MATCH (c)-[d:makes_changes_to]->(n)
#                     RETURN c.circular_number AS CircularName, c.date AS CurrDate, c.subject AS CircularSubject, 
#                         c.circular_number as NormName, c.id as document_id,
#                         n.circular_number AS Name, n.date AS Date, n.circular_number as ChangeNormName, n.id as ChangedDocumentId,
#                         d.explanation as Explanation,
#                         n.subject AS ReferredSubject, labels(n) AS NodeLabels;
#                 """
#                 result = self.graph_db.run_query(cypher_query)
#                 print(f"Re-executed query result: {result}", flush=True)

#             # Process the results
#             if len(result) >= 1:
#                 print("Results found", flush=True)
#                 for record in result:
#                     Explanation = record.get("Explanation", "Explanation not provided")
#                     referred_subject = record.get("ReferredSubject", "No alternative title")
                    
#                     document_id = record.get("document_id", "")
#                     cur_path = f"{domain}/pdf/{document_id!s}" if document_id else None
                    
#                     current_document = {
#                         "name": record["CircularName"],
#                         "date": record["CurrDate"],
#                         "norm_name": record["NormName"],
#                         "CurrSubject": record["CircularSubject"],
#                         "path": cur_path,
#                     }
                    
#                     change_doc_id = record.get("ChangedDocumentId", "")
#                     change_path = f"{domain}/pdf/{change_doc_id!s}" if change_doc_id else None
                    
#                     change_documents = {
#                         "name": record["Name"],
#                         "date": record["Date"],
#                         "explanation": Explanation,
#                         "norm_name": record["ChangeNormName"],
#                         "ReferredSubject": referred_subject,
#                         "Nodelabel": record["NodeLabels"],
#                         "path": change_path,
#                     }
                    
#                     result_json["referredDocuments"].append(change_documents)
                
#                 result_json["circular"].append(current_document)
#                 result = json.dumps(result_json)
#                 print(f"Final result: {result}", flush=True)

#                 return jsonify(
#                     {
#                         "content_type":"DzChangesUiComponent",
#                         "content": {"asstresponse":result},
#                     },
#                     )
#             else:
#                 return jsonify(
#                     {
#                         "content_type": "DzTextUiComponent",
#                         "content":{"asstresponse": "No changes found [1]"},
#                         },
#                         )
#         except KeyError:
#             return jsonify(
#                     {
#                         "content_type": "DzTextUiComponent",
#                         "content":{"asstresponse": "No changes found [2]"},
#                                                 })
#         except Exception:
#             return jsonify(
#                     {
#                         "content_type": "DzTextUiComponent",
#                         "content":{"asstresponse": "No changes found [3]"},
#                         },
#                         )

#     def __init__(self: "Changes", rule=None, methods=None, *args: Sequence, **kwargs: Mapping) -> None:
#         """Initializes a new instance of the Changes class.

#         Parameters
#         ----------
#         - cfg (Dynaconf): The configuration object.
#         - app (DZApplication): The application object.
#         - *args: Variable length argument list.
#         - **kwargs: Arbitrary keyword arguments.

#         Returns
#         -------
#         None
#         #

#         """
#         self.cfg = kwargs.get("cfg")

#         super().__init__(*args, **kwargs)

#         self.graph_db = kwargs.get("graph_db")
#         self.generator = kwargs.get("generator")
#         self.text_db = kwargs.get("text_db")
#         with contextlib.suppress(Exception):
#             self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
#         # pass



#     def explanation(self: "Changes"):
#         """Handle the explanation route.

#         Args:
#         ----
#             None

#         Returns:
#         -------
#             None

#         """
#         # Add your implementation here
#         circ1_text = " "
#         circ2_text = " "
#         data = request.json
#         start_node = data.get("startNode")
#         end_node = data.get("endNode")
#         start_node_date = data.get("startNodeDate")
#         end_node_date = data.get("endNodeDate")
#         explain_query = f"""
#         match (c:CIRCULAR {{normalized_name:"{start_node}"}})-
#         [r:makes_changes_to]-> (c2:CIRCULAR
#         {{normalized_name: "{end_node}"}})
#         return r.explanation_final as Explanation
#     """
#         try:
#             data = self.graph_db.run_query(explain_query)
#             try:
#                 return_data = data[0]["Explanation"]  # graph database lookup
#                 # print("return Data", return_data, flush=True)
#                 if return_data is None:
#                     msg = "return_data is None"
#                     raise Exception(msg)
#                 else:
#                     return jsonify(return_data)
#             except Exception:
#                 try:
#                     start_date = self.convert_date_format(start_node_date)
#                 except Exception:
#                     start_date = None
#                 if start_date is None:
#                     start_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{start_node}';")
#                 else:
#                     start_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{start_node}' AND d.meta->>'date' = '{start_date}';")
#                 if len(start_result) < 1:
#                     if start_date is None:
#                         start_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{start_node}';")
#                     else:
#                         start_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{start_node}' AND d.meta->>'date' = '{start_date}';")
#                     if len(start_result) < 1:
#                         start_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{start_node}';")
#                 try:
#                     end_date = self.convert_date_format(end_node_date)
#                 except Exception:
#                     end_date = None
#                 if end_date is None:
#                     end_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{end_node}';")
#                 else:
#                     end_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{end_node}' AND d.meta->>'date' = '{end_date}';")
#                 if len(end_result) < 1:
#                     if end_date is None:
#                         end_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_subject' = '{end_node}';")
#                     else:
#                         end_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_subject' = '{end_node}' AND d.meta->>'date' = '{end_date}';")
#                     if len(end_result) < 1:
#                         end_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{end_node}';")
#                 # path_csv = self.circulars_filename_csv_path
#                 # rbi_all_pdfs = self.circulars_path
#                 # file1_name = (path_csv.loc[path_csv["norm_number"]
#                 #                             == start_node, "File Name"].values[0])
#                 # file2_name = (path_csv.loc[path_csv["norm_number"]
#                 #                             == end_node, "File Name"].values[0])
#                 # file1_name = start_result[0]["id"] + ".pdf"
#                 # file2_name = end_result[0]["id"] + ".pdf"
#                 # print(file1_name, file2_name, flush= True)
#                 # circ1_path = os.path.join(rbi_all_pdfs, file1_name)
#                 # circ2_path = os.path.join(rbi_all_pdfs, file2_name)
#                 # print(circ1_path, circ2_path, flush=True)
#                 # circ1_text = self._read_pdf_file(circ1_path)
#                 # circ2_text = self._read_pdf_file(circ2_path)
#                 circ1_text = self.text_db.execute_query(f"SELECT text from doctext where id= '{start_node}'")[0]['text']
#                 circ2_text = self.text_db.execute_query(f"SELECT text from doctext where id= '{end_node}'")[0]['text']
#                 circ2_num_tokens = self.text_db.execute_query(f"SELECT meta from docmeta where id= '{end_node}'")[0]['meta'].get('num_tokens','')
                
#                 if circ2_num_tokens > 5000:
#                     return jsonify("Context length exceeded")
                
#                 prompt = (PromptTemplate(template=self.cfg["TEMPLATES"]
#                                             ["EXPLANATION_PROMPT"],
#                                         input_variables=["circular1","circular2"]))

#                 prompt_str = prompt.format(circular1=circ1_text, circular2=circ2_text)
#                 try:
#                     explanation_result = self.generator.generate_response(prompt_str)
#                 except Exception:
#                     return jsonify("Context length exceeded")

#                 if explanation_result == "The was an error extracting the text":
#                     return jsonify("We encountered an error, please try again.")

#                 # memorisation
#                 update_query = f"""MATCH (c:CIRCULAR \
#                     {{normalized_name:"{start_node}"}})-\
#                     [r:makes_changes_to]->(c2:CIRCULAR \
#                         {{normalized_name: "{end_node}"}})
#                 SET r.explanation_final = "{explanation_result}"
#                 """

#                 self.graph_db.run_query(update_query)

#                 return jsonify(explanation_result)

#         except Exception as e:
#             print(e,"Exception",flush=True)
#             return jsonify("The changed document is not accessible")

#     def _read_pdf_file(self: "Changes", file_name):
#             """Read the text content from a PDF file.

#             Args:
#             ----
#                 file_name (str): The path to the PDF file.

#             Returns:
#             -------
#                 str: The extracted text content from the PDF file.

#             """
#             text = ""
#             with pdfplumber.open(file_name) as pdf:
#                 for page in pdf.pages:
#                     page_text = page.extract_text()
#                     text += page_text
#             return text


#     def _extract_html(self: "Changes", output: str):
#         """Extract HTML content from a given output string.

#         Args:
#         ----
#             output (str): The output string to extract HTML content from.

#         Returns:
#         -------
#             str: The extracted HTML content, or an error message if extraction fails.

#         """
#         start_marker = "```html"
#         end_marker = "```"
#         start_index = output.lower().find(start_marker)
#         if start_index != -1:
#             # Adjust the start_index to exclude '```json'
#             start_index += len(start_marker)

#             # Extract the content from '```json' onwards
#             content_after_start = output[start_index:]

#             # Find the end of the code block
#             end_index = content_after_start.find(end_marker)
#             if end_index != -1:
#                 # Extract the content within the code block
#                 result_text = content_after_start[:end_index].strip()
#                 result_text = result_text.replace('"', '\\"')
#             else:
#                 result_text = "There was an error extracting the text"
#         else:
#             result_text = "There was an error extracting the text"

#         return result_text
