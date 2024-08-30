import contextlib
import json
from datetime import datetime
from typing import Mapping, Optional, Sequence

import pdfplumber
from flask import jsonify, request
from langchain.prompts.prompt import PromptTemplate

from backend.core.command import DZCommand

update_query = update_query = """
                MATCH (c:CIRCULAR {{normalized_name:"{start_node}"}})-\
                [r:makes_changes_to]->(c2:CIRCULAR {{normalized_name: "{end_node}"}})
                SET r.explanation_final = "{explanation_result}"
            """
circ1_text_query = """SELECT text from doctext where id= '{start_node}'")[0]['text']"""
circ2_text_query ="""SELECT text from doctext where id= '{end_node}'")[0]['text'] """
circ2_num_tokens_query = """ SELECT meta from docmeta where id= '{end_node}'")[0]['meta'].get('num_tokens','')"""
end_result_query1 = """SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{end_node}';"""
end_result_query2 = """SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{end_node}' AND d.meta->>'date' = '{end_date}';"""
end_result_query3 = """SELECT d.id from docmeta d WHERE d.meta->>'norm_subject' = '{end_node}'; """
end_result_query4 = """SELECT d.id from docmeta d WHERE d.meta->>'norm_subject' = '{end_node}' AND d.meta->>'date' = '{end_date}'"""
end_result_query5 ="""SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{end_node}';"""

start_result_query1 = """ SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{start_node}';"""
start_result_query2 = """ SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{start_node}' AND d.meta->>'date' = '{start_date}';"""
start_result_query3 = """ SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{start_node}';"""
start_result_query4 = """SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{start_node}' AND d.meta->>'date' = '{start_date}' """
start_result_query5 = """ SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{start_node}';"""

explain_query = """
        match (c:CIRCULAR {{normalized_name:"{start_node}"}})-
        [r:makes_changes_to]-> (c2:CIRCULAR
        {{normalized_name: "{end_node}"}})
        return r.explanation_final as Explanation
    """

cypher_query1 = """
                MATCH (c {{normalized_name: '{context}'}})
                OPTIONAL MATCH (c)-[:has_title]->(c_title)
                MATCH (c)-[d:makes_changes_to]->(n)
                OPTIONAL MATCH (n)-[:has_title]->(n_title)
                RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName, c.document_id as document_id,
                n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName, n.document_id as ChangedDocumentId,
                d.explanation as Explanation,
                n_title.subject AS ReferredSubject, labels(n) AS NodeLabels;
                """  
cypher_query2 = """
                MATCH (c {{normalized_name: '{context}', date: '{context_date}'}})
                OPTIONAL MATCH (c)-[:has_title]->(c_title)
                MATCH (c)-[d:makes_changes_to]->(n)
                OPTIONAL MATCH (n)-[:has_title]->(n_title)
                RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName, c.document_id as document_id,
                n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName, n.document_id as ChangedDocumentId,
                d.explanation as Explanation,
                n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """
cypher_query3 = """
                    MATCH (c {{normalized_name: '{context}', date: '{context_date}'}})
                    OPTIONAL MATCH (c)-[:has_title]->(c_title)
                    MATCH (c)-[d:makes_changes_to]->(n)
                    OPTIONAL MATCH (n)-[:has_title]->(n_title)
                    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName, c.document_id as document_id,
                    n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName, n.document_id as ChangedDocumentId,
                    d.explanation as Explanation,
                    n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """
                    
result_query1 = """SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{curr_norm_name}';"""
result_query2 ="""SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{curr_norm_name}' AND d.meta->>'date' = '{curr_date}'; """
result_query3 = """SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}'; """
result_query4 = """SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}' AND d.meta->>'date' = '{curr_date}'; """
result_query5 = """SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}';"""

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
            result_query1 = result_query1.format(curr_norm_name=curr_norm_name)
            result = self.text_db.execute_query(result_query1)
        else:
            result_query2 = result_query2.format(curr_norm_name=curr_norm_name,curr_date=curr_date)
            result = self.text_db.execute_query(result_query2)
        if len(result) < 1:
            if curr_date is None:
                result_query3 = result_query3.format(curr_name=curr_name)
                result = self.text_db.execute_query(result_query3)
            else:
                result_query4 = result_query4.format(curr_name=curr_name,curr_date=curr_date)
                result = self.text_db.execute_query(result_query4)
            if len(result) < 1:
                result_query5 = result_query5.format(curr_name=curr_name)
                result = self.text_db.execute_query(result_query5)

        domain = cfg['DOMAIN']
        return [
                f"https://{domain}/pdf/{i['id']!s}"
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
            # self.graph_db = kwargs["graph_db"]
            session = kwargs["session"]
            self.text_db = kwargs["text_db"]
            cfg = kwargs["cfg"]
            domain = cfg.get('DOMAIN')


            user_input = kwargs.get("user_input", None)
            # print(user_input, flush=True)
            if user_input and len(user_input) > 1:
                context = " ".join(kwargs["user_input"][1:])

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
                # cypher_query = f"""
                # MATCH (c {{normalized_name: '{context}'}})
                # OPTIONAL MATCH (c)-[:has_title]->(c_title)
                # MATCH (c)-[d:makes_changes_to]->(n)
                # OPTIONAL MATCH (n)-[:has_title]->(n_title)
                # RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName, c.document_id as document_id,
                # n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName, n.document_id as ChangedDocumentId,
                # d.explanation as Explanation,
                # n_title.subject AS ReferredSubject, labels(n) AS NodeLabels;
                # """
                cypher_query = cypher_query1.format(context=context)
            else:
                # cypher_query = f"""
                #     MATCH (c {{normalized_name: '{context}', date: '{context_date}'}})
                #     OPTIONAL MATCH (c)-[:has_title]->(c_title)
                #     MATCH (c)-[d:makes_changes_to]->(n)
                #     OPTIONAL MATCH (n)-[:has_title]->(n_title)
                #     RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName, c.document_id as document_id,
                #     n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName, n.document_id as ChangedDocumentId,
                #     d.explanation as Explanation,
                #     n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """
                cypher_query = cypher_query2.format(context=context,context_date=context_date)
            result = self.graph_db.run_query(cypher_query)
            if len(result) < 1:
               
                context_date = self.convert_date_format(context_date)

                # cypher_query = f"""
                #     MATCH (c {{normalized_name: '{context}', date: '{context_date}'}})
                #     OPTIONAL MATCH (c)-[:has_title]->(c_title)
                #     MATCH (c)-[d:makes_changes_to]->(n)
                #     OPTIONAL MATCH (n)-[:has_title]->(n_title)
                #     RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName, c.document_id as document_id,
                #     n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName, n.document_id as ChangedDocumentId,
                #     d.explanation as Explanation,
                #     n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """
                cypher_query = cypher_query3.format(context=context,context_date=context_date)
                result = self.graph_db.run_query(cypher_query)
            if len(result) >= 1:
                for record in result:
                    Explanation = record["Explanation"] if record["Explanation"] else "Explanation not provided"
                    referred_subject = record["ReferredSubject"] if record["ReferredSubject"] else "No alternative title"
                    document_id = record.get("document_id","")
                    if document_id:
                        cur_path = f"{domain}/pdf/{document_id!s}"
                    else:
                        cur_path = None
                    current_document = {
                        "name": record["CircularName"],
                        "date": record["CurrDate"],
                        "norm_name": record["NormName"],
                        "CurrSubject": record["CircularSubject"],
                        "path":cur_path,
                    }

                    change_doc_id = record.get("ChangedDocumentId","")
                    if change_doc_id:
                        change_path =f"{domain}/pdf/{change_doc_id!s}"
                    else:
                        change_path = None
                    if record["Date"] is None:
                        change_documents = {
                            "name": record["Name"],
                            "date": record["Year"],
                            "explanation": Explanation,
                            "norm_name": record["ChangeNormName"],
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record["NodeLabels"],
                            "path": change_path,
                        }
                        result_json["referredDocuments"].append(change_documents)
                    elif record["Year"] is None:
                        change_documents = {
                            "name": record["Name"],
                            "date": record["Date"],
                            "explanation": Explanation,
                            "norm_name": record["ChangeNormName"],
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record["NodeLabels"],
                            "path": change_path,
                        }
                        result_json["referredDocuments"].append(change_documents)
                result_json["circular"].append(current_document)
                result = json.dumps(result_json)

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


    def escape_cypher_string(self,value):
        # Escape characters that could potentially alter the query
        return value.replace('\\', '\\\\').replace('"', '\\"')
    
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
    #     explain_query = f"""
    #     match (c:CIRCULAR {{normalized_name:"{start_node}"}})-
    #     [r:makes_changes_to]-> (c2:CIRCULAR
    #     {{normalized_name: "{end_node}"}})
    #     return r.explanation_final as Explanation
    # """
        try:
            explain_query = explain_query.format(start_node=start_node,end_node=end_node)
            data = self.graph_db.run_query(explain_query)
            try:
                return_data = data[0]["Explanation"]  # graph database lookup
                # print("return Data", return_data, flush=True)
                if return_data is None:
                    msg = "return_data is None"
                    raise Exception(msg)
                else:
                    return jsonify(return_data)
            except Exception:
                try:
                    start_date = self.convert_date_format(start_node_date)
                except Exception:
                    start_date = None
                if start_date is None:
                    start_result_query1 = start_result_query1.format(start_node=start_node)
                    start_result = self.text_db.execute_query(start_result_query1)
                else:
                    start_result_query2 = start_result_query2.format(start_node=start_node,start_date=start_date)
                    start_result = self.text_db.execute_query(start_result_query2)
                if len(start_result) < 1:
                    if start_date is None:
                        start_result_query3 =start_result_query3.format(start_node=start_node)
                        start_result = self.text_db.execute_query(start_result_query3)
                    else:
                        start_result_query4 = start_result_query4.format(start_node=start_node,start_date=start_date)
                        start_result = self.text_db.execute_query(start_result_query4)
                    if len(start_result) < 1:
                        start_result_query5 = start_result_query5.format(start_node=start_node)
                        start_result = self.text_db.execute_query(start_result_query5)
                try:
                    end_date = self.convert_date_format(end_node_date)
                except Exception:
                    end_date = None
                if end_date is None:
                    # end_result = self.text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{end_node}';")
                    end_result_query1 = end_result_query1.format(end_node=end_node)
                    end_result = self.text_db.execute_query(end_result_query1)

                else:
                    end_result_query2 = end_result_query2.format(end_node=end_node,end_date=end_date)
                    end_result = self.text_db.execute_query(end_result_query2)
                if len(end_result) < 1:
                    if end_date is None:
                        end_result_query3 = end_result_query3.format(end_node=end_node)
                        end_result = self.text_db.execute_query(end_result_query3)
                    else:
                        end_result_query4 =end_result_query4.format()
                        end_result = self.text_db.execute_query(end_result_query4)
                    if len(end_result) < 1:
                        end_result_query5 = end_result_query5.format(end_node=end_node)
                        end_result = self.text_db.execute_query(end_result_query5)
                # circ1_text = self.text_db.execute_query(f"SELECT text from doctext where id= '{start_node}'")[0]['text']
                # circ2_text = self.text_db.execute_query(f"SELECT text from doctext where id= '{end_node}'")[0]['text']
                # circ2_num_tokens = self.text_db.execute_query(f"SELECT meta from docmeta where id= '{end_node}'")[0]['meta'].get('num_tokens','')
                circ1_text_query = circ1_text_query.format(start_node=start_node)
                circ2_text_query = circ2_text_query.format(end_node=end_node)
                circ2_num_tokens_query = circ2_num_tokens_query.format(end_node=end_node)
                circ1_text = self.text_db.execute_query(circ1_text_query)
                circ2_text = self.text_db.execute_query(circ2_text_query)
                circ2_num_tokens = self.text_db.execute_query(circ2_num_tokens_query)
                
                if circ2_num_tokens > 5000:
                    return jsonify("Context length exceeded")
                
                prompt = (PromptTemplate(template=self.cfg["TEMPLATES"]
                                            ["EXPLANATION_PROMPT"],
                                        input_variables=["circular1","circular2"]))

                prompt_str = prompt.format(circular1=circ1_text, circular2=circ2_text)
                try:
                    explanation_result = self.generator.generate_response(prompt_str)
                except Exception:
                    return jsonify("Context length exceeded")

                if explanation_result == "The was an error extracting the text":
                    return jsonify("We encountered an error, please try again.")

                # memorisation
                # update_query = f"""MATCH (c:CIRCULAR \
                #     {{normalized_name:"{start_node}"}})-\
                #     [r:makes_changes_to]->(c2:CIRCULAR \
                #         {{normalized_name: "{end_node}"}})
                # SET r.explanation_final = "{explanation_result}"
                # """
                escaped_start_node = self.escape_cypher_string(start_node)
                escaped_end_node = self.escape_cypher_string(end_node)
                escaped_explanation_result = self.escape_cypher_string(explanation_result)
                update_query = update_query.format(start_node=escaped_start_node,end_node=escaped_end_node, explanation_result=escaped_explanation_result)
                self.graph_db.run_query(update_query)

                return jsonify(explanation_result)

        except Exception as e:
            print(e,"Exception",flush=True)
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
