import contextlib
import json
import os
from typing import Optional

import pdfplumber
from backend.core.command import DZCommand
from flask import jsonify, request
from langchain.prompts.prompt import PromptTemplate
from datetime import datetime
# from backend.domain.complieaze import DzComplieaze as application

class Changes(DZCommand):
    """A class representing a command to retrieve changes made to circular documents.
    Inherits from DZCommand.
    """

    def convert_date_format(self, date_str):
    # Parse the date string into a datetime object
        date_obj = datetime.strptime(date_str, "%d-%m-%Y")
        
        # Format the datetime object into the desired format
        new_date_str = date_obj.strftime("%d-%-m-%Y")
    
        return new_date_str

    def run(self, context_document: Optional[str] = None, **kwargs):
        """Executes the command to retrieve changes made to circular documents.

        Args:
        ----
        context_document (Optional[str], optional): The normalized name of the circular document to use as context.
            Defaults to None. If not provided, the function attempts to retrieve the context document from the session.
        **kwargs: Arbitrary keyword arguments. Expected to contain 'graph_db' and 'session'.

        Returns:
        -------
        JSON response containing information about changes made to circular documents.

        """
        with contextlib.suppress(Exception):
            context_document = request.json["context_document"]
        try:
            graph_db = kwargs["graph_db"]
            session = kwargs["session"]
            context_date = None

            user_input = kwargs.get('user_input', None)
            # print(user_input, flush=True)
            if user_input and len(user_input) > 1:
                # if len(user_input) > 1:
                context = " ".join(kwargs["user_input"][1:])
                # print('qqqqqqqqq', kwargs['user_input'], flush=True)
                # print('wwwwwwwww', context, flush=True)
            elif context_document:
                context = context_document
            else:
                context = session.get("context_document", None)
                context_date = session.get("context_date", None)
            context = context.replace(" ", "").replace("\n", "")
            if context is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            result_json = {
                "circular": [],
                "referredDocuments": [],
                "relationship": "makes changes to",
            }
            if context_date is None:
                cypher_query = f"""
                MATCH (c:CIRCULAR {{normalized_name: '{context}'}})
                MATCH (c)-[:has_title]->(c_title)
                MATCH (c)-[d:makes_changes_to]->(n)
                OPTIONAL MATCH (n)-[:has_title]->(n_title)
                RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
                n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
                d.explanation as Explanation,
                n_title.subject AS ReferredSubject, labels(n) AS NodeLabels;
                """
            else:
                cypher_query = f"""
                    MATCH (c:CIRCULAR {{normalized_name: '{context}', date: '{context_date}'}})
                    MATCH (c)-[:has_title]->(c_title)
                    MATCH (c)-[d:makes_changes_to]->(n)
                    OPTIONAL MATCH (n)-[:has_title]->(n_title)
                    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
                    n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
                    d.explanation as Explanation,
                    n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """
            result = graph_db.run_query(cypher_query)
            if len(result) < 1:
                context_date = self.convert_date_format(context_date)
                cypher_query = f"""
                    MATCH (c:CIRCULAR {{normalized_name: '{context}', date: '{context_date}'}})
                    MATCH (c)-[:has_title]->(c_title)
                    MATCH (c)-[d:makes_changes_to]->(n)
                    OPTIONAL MATCH (n)-[:has_title]->(n_title)
                    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
                    n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
                    d.explanation as Explanation,
                    n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """
                result = graph_db.run_query(cypher_query)
            if len(result) >= 1:
                for record in result:
                    Explanation = record["Explanation"] if record["Explanation"] else "Explanation not provided"
                    referred_subject = record["ReferredSubject"] if record["ReferredSubject"] else "No alternative title"
                    current_document = {
                        "name": record["CircularName"],
                        "date": record["CurrDate"],
                        "norm_name": record["NormName"],
                        "CurrSubject": record["CircularSubject"],
                    }
                    if record["Date"] is None:
                        change_documents = {
                            "document": record["Name"],
                            "date": record["Year"],
                            "explanation": Explanation,
                            "norm_name": record["ChangeNormName"],
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record["NodeLabels"],
                        }
                        result_json["referredDocuments"].append(change_documents)
                    elif record["Year"] is None:
                        change_documents = {
                            "document": record["Name"],
                            "date": record["Date"],
                            "explanation": Explanation,
                            "norm_name": record["ChangeNormName"],
                            "ReferredSubject": referred_subject,
                            "Nodelabel": record["NodeLabels"],
                        }
                        result_json["referredDocuments"].append(change_documents)
                result_json["circular"].append(current_document)
                result = json.dumps(result_json)

                return jsonify(
                    {
                        "content_type":"DzChangesUiComponent",
                        "content": result},
                    )
            else:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No changes found"},
                        },
                        )
        except KeyError as k:
            # print(k, "Key error", flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No changes found"},
                                                })
        except Exception as e:
            # print(e, "Exception", flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "No changes found"},
                        },
                        )

    def __init__(self, rule=None, methods=None, *args, **kwargs) -> None:
    # def __init__(self, *args, **kwargs) -> None:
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

        # self.app = kwargs.get('app')
        super().__init__(*args, **kwargs)
        # print(app)
        # print(isinstance(app, application))
        # print(isinstance(app, application))
        # self.meter = self.app.import_name

        self.circulars_path = self.cfg["DATA"]["CIRCULARS_PATH"]
        self.circulars_filename_csv_path = self.cfg["DATA"]["CIRCULARS_FILENAME_CSV_PATH"]

        self.graph_db = kwargs.get("graph_db")
        self.generator = kwargs.get("generator")
        with contextlib.suppress(Exception):
            self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
        # self.graph_db = self.app.chat_bot.graph_db
        # self.graph_driver = self.graph_db
        # self.register_routes()
        # pass



    def register_routes(self) -> None:
        """Registers routes for the command.

        Args:
        ----
            None

        Returns:
        -------
            None

        """
        self.app.add_url_rule(
            "/explanation",
            endpoint="explanation",
            view_func=self.explanation,
            methods=["POST"],
        )

    def explanation(self):
        """Handles the explanation route.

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
        explain_query = f"""
        match (c:CIRCULAR {{normalized_name:"{start_node}"}})-[r:makes_changes_to]-> (c2:CIRCULAR {{normalized_name: "{end_node}"}})
        return r.explanation_final as Explanation
    """
        try:
            data = None
            # with self.graph_driver.session() as neo_session:
            #     # result = self.graph_driver.run(explain_query)
            #     result = neo_session.execute_query(explain_query)
            #     data = deepcopy(result.data())
            data = self.graph_db.run_query(explain_query)
            # if data is None:
            #     return jsonify("The changed document is not accessible")

            if data[0]["Explanation"]:  # graph database lookup
                return jsonify(data[0]["Explanation"])
            else:
                # path_csv = pd.read_csv(self.cfg['DATA']['GRAPH_METADATA_CSV_PATH'])
                # path_csv = pd.read_csv("/home/ubuntu/complieaze/bankereaze/frontend/src/circular_filenames_rbi_sebi_v3.csv")
                # sebi_all_pdfs = self.cfg['DATA']['SEBI_ALL_PDFS']
                # sebi_all_pdfs = "/home/ubuntu/complieaze/bankereaze/frontend/build/Circular_Files/"

                path_csv = self.circulars_filename_csv_path
                sebi_all_pdfs = self.circulars_path
                file1_name = path_csv.loc[path_csv["norm_number"] == start_node, "File Name"].values[0]
                file2_name = path_csv.loc[path_csv["norm_number"] == end_node, "File Name"].values[0]
                circ1_path = os.path.join(sebi_all_pdfs, file1_name)
                circ2_path = os.path.join(sebi_all_pdfs, file2_name)
                # if os.path.exists(circ1_path) and os.path.exists(circ2_path):
                circ1_text = self._read_pdf_file(circ1_path)
                circ2_text = self._read_pdf_file(circ2_path)
                prompt = PromptTemplate(template=self.cfg["TEMPLATES"]["EXPLANATION_PROMPT"],
                                        input_variables=["circular1","circular2"])

                # explanation_chain = LLMChain(llm=llm, prompt=prompt)
                # explanation_result = explanation_chain.run(circular1 = circ1_text, circular2 = circ2_text)
                # if cfg.MODEL_PATH == "gpt-4-1106-preview":
                #     explanation_result = self._extract_html(explanation_result)

                prompt_str = prompt.format(circular1=circ1_text, circular2=circ2_text)
                explanation_result = self.generator.generate_response(prompt_str)

                if explanation_result == "The was an error extracting the text":
                    return jsonify("We encountered an error, please try again.")

                # memoisation
                update_query = f"""MATCH (c:CIRCULAR {{normalized_name:"{start_node}"}})-[r:makes_changes_to]->(c2:CIRCULAR {{normalized_name: "{end_node}"}})
                SET r.explanation_final = "{explanation_result}"
                """

                self.graph_db.run_query(update_query)
                # with self.graph_driver.session() as neo_session:
                #     # self.graph_driver.run(update_query)
                #     neo_session.run(update_query)

                return jsonify(explanation_result)

        except Exception:
            return jsonify("The changed document is not accessible")

    def _read_pdf_file(self, file_name):
            """Reads the text content from a PDF file.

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


    def _extract_html(self, output: str):
        """Extracts HTML content from a given output string.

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
