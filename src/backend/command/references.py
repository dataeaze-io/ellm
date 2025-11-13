"""Module for References command functionality."""
import contextlib
import json
from datetime import datetime
from typing import Mapping, Optional, Sequence
from src.backend.core.command import DZCommand
from flask import jsonify, request
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.utils.tracer import trace
from src.backend.utils.db_ingestion_status import check_graph_db_ingestion_status
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.utils.get_regulators import get_regulators

logger = logger.bind(phase="application")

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
        return [
                f"{domain}/pdf/{i['id']!s}"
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
    @trace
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
            domain = self.cfg["DOMAIN"]
            with contextlib.suppress(Exception):
                context_document = request.json["context_document"]

            user_input = kwargs.get("user_input", None)
            if user_input and len(user_input) > 1:
                context = " ".join(kwargs["user_input"][1:])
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
            logger.info("references", context)

            if context is None:
                return jsonify({"asstresponse": "Error: No context provided."})
            if context_date is None:
                

                cypher_query = f"""
                    MATCH (c {{norm_number: '{context}'}})
                    
                    MATCH (c)-[r:refers_to]->(n)
                    
                    RETURN 
                    c.circular_number AS CircularName,
                    c.date AS CurrDate,
                    c.subject AS CircularSubject,
                    c.norm_number as NormName,
                    c.id as document_id,
                    n.circular_number AS Name,
                    n.date AS Date,
                    n.norm_number as ChangeNormName,
                    n.id as ReferredDocumentId,
                    n.subject as ReferredSubject,
                    r.explanation as Explanation,
                    labels(n) AS NodeLabels,
                    COUNT(r) AS RefCount; """

            else:
                cypher_query = f"""
                    MATCH (c {{norm_number: '{context}', date: '{context_date}'}})
                    MATCH (c)-[r:refers_to]->(n)
                    
                   RETURN 
                    c.circular_number AS CircularName,
                    c.date AS CurrDate,
                    c.subject AS CircularSubject,
                    c.norm_number as NormName,
                    c.id as document_id,
                    n.circular_number AS Name,
                    n.date AS Date,
                    n.norm_number as ChangeNormName,
                    n.id as ReferredDocumentId,
                    n.subject as ReferredSubject,
                    r.explanation as Explanation,
                    labels(n) AS NodeLabels,
                    COUNT(r) AS RefCount;"""
            data = self.graph_db.run_query(cypher_query)
            if len(data) < 1:

                context_date = self.convert_date_format(context_date)
                cypher_query = f"""
                    MATCH (c {{norm_number: '{context}', date: '{context_date}'}})
                    MATCH (c)-[r:refers_to]->(n)
                    
                    RETURN 
                   c.circular_number AS CircularName,
                    c.date AS CurrDate,
                    c.subject AS CircularSubject,
                    c.norm_number as NormName,
                    c.id as document_id,
                    n.circular_number AS Name,
                    n.date AS Date,
                    n.norm_number as ChangeNormName,
                    n.id as ReferredDocumentId,
                    n.subject as ReferredSubject,
                    r.explanation as Explanation,
                    labels(n) AS NodeLabels,
                    COUNT(r) AS RefCount;"""
                data = self.graph_db.run_query(cypher_query)
            if len(data) >= 1:
                for record in data:
                    Explanation = (
                        record["Explanation"] if record["Explanation"] else "Explanation not provided"
                    )
                    referred_subject = (
                        record["ReferredSubject"] if record["ReferredSubject"] else "No alternative title"
                    )
                    document_id = record.get("document_id", "")
                    limit_allowed,jsonfied_response = self.audit.audit_access({"document_id":document_id,"subject":record["CircularSubject"]},use_function_name_as_class_name=False)
                    if not limit_allowed:
                        return jsonfied_response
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
                        "pdf_id":ref_doc_id,
                        "ref_count": record.get("RefCount", 0)
                    }

                    result_json["referredDocuments"].append(referred_document)
                del record
                result_json["circular"].append(current_document)
                
                del data

                return jsonify(
                    {
                        "content_type": "DzReferencesUiComponent",
                        "content": {
                            "asstresponse": json.dumps(result_json),
                        },
                    },
                )
            else:
                return check_graph_db_ingestion_status(kwargs)
                
        except Exception as e:
            logger.error(f"Error in References command: {e}", exc_info=True)
            try:
                session = kwargs["session"]
                cfg = kwargs["cfg"]
                regulators = get_regulators(session, cfg)
                public_regulators = cfg.get("PUBLIC_REGULATORS", [])
                # Split regulators string by "', '" to get list of regulator names
                regulators_list = regulators.split("', '")
                if any(r.lower() in [p.lower() for p in public_regulators] for r in regulators_list):
                    return check_graph_db_ingestion_status(kwargs)
            except Exception as ingestion_error:
                logger.error(f"[references] Error in fallback handling: {ingestion_error}", exc_info=True)

            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No relationships for this document [1]",
                    },
                },
            )
        finally:
            for var in ["data", "record", "result_json"]:
                if var in locals():
                    del locals()[var]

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