"""Module for References command functionality."""
import contextlib
import json
from datetime import datetime
from typing import Mapping, Optional, Sequence

from backend.core.command import DZCommand
from flask import jsonify, request
from backend.non_functional_block.rbac.access_required import access_required
from backend.license_manager.billing_spike_guard import BillingSpikeException


class References(DZCommand):
    """Represent a references command class.

    This class inherits from DZCommand and provides
    functionality to retrieve and format reference information.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the references command.

    """

    def get_citations(self, cfg, response_json, text_db):
        # pdf_folder_path = cfg["DATA"]["RBI_PDFS_PATH"]
        curr_name = response_json["name"]
        curr_norm_name = response_json["norm_name"]
        curr_date = response_json["date"]
        domain = cfg["DOMAIN"]
        try:
            curr_date = self.convert_date_format(curr_date)
        except Exception:
            curr_date = None
        if curr_date is None:
            result = text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{curr_norm_name}';")
        else:
            result = text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'norm_number' = '{curr_norm_name}' AND d.meta->>'date' = '{curr_date}';")
        if len(result) < 1:
            if curr_date is None:
                result = text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}';")
            else:
                result = text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}' AND d.meta->>'date' = '{curr_date}';")
            if len(result) < 1:
                result = text_db.execute_query(f"SELECT d.id from docmeta d WHERE d.meta->>'subject' = '{curr_name}';")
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
        return [
                f"{domain}/pdf/{i['id']!s}"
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

    @access_required()
    def run(self: "References", context_document: Optional[str] = None, context_date: Optional[str] = None,
            **kwargs: Mapping) -> jsonify:
        """Execute the references command.

        Retrieves the context document from the session and fetches
        reference information from the graph database.

        Args:
        ----
            context_document (Optional[str], optional): The normalized name
            of the circular document to use as context.
                Defaults to None. If not provided, the function attempts
                to retrieve the context document from the session.
            **kwargs (dict): Keyword arguments containing the graph
            database and session data.

        Returns:
        -------
            JSON response: A JSON formatted response containing reference information.

        """
        try:
            self.graph_db = kwargs["graph_db"]
            session = kwargs["session"]
            self.text_db = kwargs["text_db"]
            # self.audit = kwargs["audit"]
            # cfg = kwargs["cfg"]
            domain = self.cfg["DOMAIN"]
            with contextlib.suppress(Exception):
                context_document = request.json["context_document"]

            user_input = kwargs.get("user_input", None)
            # print(user_input, flush=True)
            if user_input and len(user_input) > 1:
                context = " ".join(kwargs["user_input"][1:])
                # print(user_input, flush=True)
                # context = user_input[1]
                # if len(user_input) > 2:
                #     context_date = user_input[2].replace(".","-").replace("/","-")
                # print('qqqqqqqqq', kwargs['user_input'],context,context_date, flush=True)
                # context= context.split(" ")[0]
                # print('wwwwwwwww', context, flush=True)
            elif context_document:
                context = context_document
                context_date = context_date
            else:
                context = session.get("context_document", None)
                context_date = session.get("context_date", None)
            context = context.replace(" ", "").strip()
            result_json = {
                "circular": [],
                "referredDocuments": [],
                "relationship": "refers to",
            }
            print("references", context, flush=True)

            if context is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            if context_date is None:
                

                cypher_query = f"""
                    MATCH (c {{norm_number: '{context}'}})
                    
                    MATCH (c)-[r:refers_to]->(n)
                    
                    RETURN c.circular_number AS CircularName, c.date AS CurrDate, c.subject AS CircularSubject, c.norm_number as NormName, c.id as document_id,
                    n.circular_number AS Name, n.date AS Date, n.norm_number as ChangeNormName, n.id as ReferredDocumentId,n.subject as ReferredSubject,
                    r.explanation as Explanation,
                    labels(n) AS NodeLabels; """

            else:
                cypher_query = f"""
                    MATCH (c {{norm_number: '{context}', date: '{context_date}'}})
                    MATCH (c)-[r:refers_to]->(n)
                    
                    RETURN c.circular_number AS CircularName, c.date AS CurrDate, c.subject AS CircularSubject, c.norm_number as NormName, c.id as document_id,
                    n.circular_number AS Name, n.date AS Date, n.norm_number as ChangeNormName, n.id as ReferredDocumentId,n.subject as ReferredSubject,
                    r.explanation as Explanation,
                    labels(n) AS NodeLabels;"""
            print(cypher_query, flush=True)
            data = self.graph_db.run_query(cypher_query)
            if len(data) < 1:

                context_date = self.convert_date_format(context_date)
                cypher_query = f"""
                    MATCH (c {{norm_number: '{context}', date: '{context_date}'}})
                    MATCH (c)-[r:refers_to]->(n)
                    
                    RETURN c.circular_number AS CircularName, c.date AS CurrDate, c.subject AS CircularSubject, c.norm_number as NormName, c.id as document_id,
                    n.circular_number AS Name, n.date AS Date, n.norm_number as ChangeNormName, n.id as ReferredDocumentId,n.subject as ReferredSubject,
                    r.explanation as Explanation,
                    labels(n) AS NodeLabels;"""
                data = self.graph_db.run_query(cypher_query)
            print(data, flush=True)
            if len(data) >= 1:
                print("111111111", flush=True)
                for record in data:
                    Explanation = (
                        record["Explanation"] if record["Explanation"] else "Explanation not provided"
                    )
                    referred_subject = (
                        record["ReferredSubject"] if record["ReferredSubject"] else "No alternative title"
                    )
                    document_id = record.get("document_id", "")
                    audit_result = self.audit.audit_access({"document_id":document_id,"subject":record["CircularSubject"]},use_function_name_as_class_name=False)
                    if not audit_result:
                        return jsonify(
                            {
                                "content_type": "DzTextUiComponent",
                                "content": {
                                    "asstresponse": "Usage limit exceeded. Upgrade your plan ."
                                },
                            }
                        )
                    cur_path = f"{domain}/pdf/{document_id!s}" if document_id else None

                    current_document = {
                        "name": record["CircularName"],
                        "date": record["CurrDate"],
                        "norm_name": record["NormName"],
                        "CurrSubject": record["CircularSubject"],
                        "path": cur_path,
                        "pdf_id":document_id
                    }

                    ref_doc_id = record.get('ReferredDocumentId', '')
                    ref_path = f"{domain}/pdf/{ref_doc_id!s}" if ref_doc_id else None

                    if record["ChangeNormName"] is not None:
                        ref_norm_number = record["ChangeNormName"]
                    else:
                        ref_norm_number = record["Name"]
                    referred_document = {
                        "name": record["Name"],
                        "date": record["Date"] if record["Date"] else record.get("Year"),
                        "norm_name": ref_norm_number,
                        "explanation": Explanation,
                        "ReferredSubject": referred_subject,
                        "Nodelabel": record["NodeLabels"],
                        "path": ref_path,
                        "pdf_id":ref_doc_id
                    }

                    result_json["referredDocuments"].append(referred_document)
                    print("QQQQQQQ", flush=True)

                result_json["circular"].append(current_document)

                return jsonify(
                    {
                        "content_type": "DzReferencesUiComponent",
                        "content": {
                            "asstresponse": json.dumps(result_json),
                        },
                    },
                )
            else:
                return jsonify(
                    {
                        "content_type": "DzReferencesUiComponent",
                        "content": {
                            "asstresponse": "No relationships for this document [1]",
                        },
                    },
                )
        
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
                    "content_type": "DzReferencesUiComponent",
                    "content": {
                        "asstresponse": "No relationships for this document [2]",
                    },
                },
            )
        except Exception:
            return jsonify(
                {
                    "content_type": "DzReferencesUiComponent",
                    "content": {
                        "asstresponse": "No relationships for this document [3]",
                    },
                },
            )

    def __init__(self: "References", rule, methods,
                 *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        Parameters
        ----------
        - cfg (Dynaconf): The configuration object.
        - app (DZApplication): The application object.
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        self.cfg = kwargs["cfg"]
        self.app = kwargs["app"]
        self.audit = kwargs["audit"]
        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)