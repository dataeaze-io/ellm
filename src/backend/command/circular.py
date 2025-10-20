"""Module for Circular command functionality."""


from datetime import datetime
from typing import Mapping, Optional, Sequence
import json
from flask import jsonify
from src.backend.core.command import DZCommand
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.utils.tracer import trace
from src.backend.utils.get_regulators import get_regulators
from src.backend.utils.db_ingestion_status import handle_textdb_failure
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

logger = logger.bind(phase="application")

class Circular(DZCommand):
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
    
    def get_regulator(self):
        if self.session is None:
                regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]
                regulators = "', '".join(regulator_list)
        else:
            if "topics" not in self.session:
                self.session["topics"] = None
                regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]
                regulators = "', '".join(regulator_list)
            else:
                regulator_list = self.session["topics"]
                if regulator_list is None or len(regulator_list) == 0 :
                    regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]
                    regulators = "', '".join(regulator_list)
                else:
                    if len(regulator_list) > 1:
                        regulator_list.sort()
                        regulator_list = [ i.replace(" ","_").lower() for i in regulator_list]
                        regulators = "', '".join(regulator_list)
                    else:
                        regulator_list = [ i.replace(" ","_").lower() for i in regulator_list]
                        regulators = "', '".join(regulator_list)
        return regulators

    @access_required()
    @trace
    def run(self: "Circular", context_document: Optional[str] = None, context_date: Optional[str] = None,
            **kwargs: Mapping) -> jsonify:
        try:
            self.text_db = kwargs["text_db"]
            self.session = kwargs["session"]
            regulators = get_regulators(self.session,cfg = kwargs["cfg"])
            domain = self.cfg["DOMAIN"]
            # self.vector_db = kwargs['vector_db']
            self.embedding_model = kwargs["embedding_model"]
            user_input = kwargs.get("user_input", None)
            if user_input and len(user_input) > 1:
                context_document = " ".join(kwargs["user_input"][1:])
            self.session["qa_context_circular"] = context_document
            self.session["mode"] = "circularqa"

            context_document = context_document.replace(" ","").strip()
            if context_date is not None:
                metadatas =  self.text_db.execute_query(f"""SELECT d.meta, d.regulator FROM docmeta d WHERE (d.meta->>'norm_number' = '{context_document}' OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%{context_document}') AND d.meta->>'date' = '{context_date}' AND regulator IN ('{regulators}');""")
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
                    metadatas =  self.text_db.execute_query(f"""SELECT d.meta,d.regulator FROM docmeta d WHERE (d.meta->>'norm_number' = '{context_document}' OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%{context_document}') AND d.meta->>'date' = '{context_date}' AND regulator IN ('{regulators}');""")
            else:
                metadatas =  self.text_db.execute_query(f"""SELECT d.meta,d.regulator FROM docmeta d WHERE (d.meta->>'norm_number' = '{context_document}' OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%{context_document}') AND regulator IN ('{regulators}');""")

            if len(metadatas) < 1:
                metadatas =  self.text_db.execute_query(f"""SELECT d.meta,d.regulator FROM docmeta d WHERE (d.meta->>'norm_subject' = '{context_document}' OR REPLACE(d.meta->>'subject', ' ', '') LIKE '%{context_document}') AND regulator IN ('{regulators}');""")

            # Check if we have any results after all queries
            if len(metadatas) < 1:
                return jsonify({
                    "content_type": "DzTextUiComponent",
                    "content": {"asstresponse": f"No circular found for: {context_document}"},
                })

            pdf_id = metadatas[0]["meta"]["id"]
            self.session["document_id"] = pdf_id            
            if not self.cfg["DISABLE_VECTOR_DB"]:
                self.build_vector_DB(circular_id=pdf_id)
            pdf_path = f"{domain}/pdf/{pdf_id!s}"
            if self.cfg["PLATFORM"] == 'ON_PREMISE':
                circular_number = metadatas[0]["meta"]["subject"]
            else:
                circular_number = metadatas[0]["meta"].get("table_circular_number", metadatas[0]["meta"]["subject"])
            subject = metadatas[0]["meta"]["subject"]
            self.session["subject"]=subject
            audit_limit_allowed,jsonfied_result = self.audit.audit_access({"document_id":pdf_id,"subject":subject},use_function_name_as_class_name=False)
            if not audit_limit_allowed:
                return jsonfied_result
            date = metadatas[0]["meta"]["date"]
            regulator  = metadatas[0]["regulator"]
            regulator = regulator.upper()
            self.session["regulator"]  = regulator

            try:
                summary = metadatas[0]["meta"]["summary"]
            except Exception:
                summary = None
            metadta_dic = {
                    "name": subject if circular_number == "NA" else circular_number,
                    "date":date,
                    "subject":subject,
                    "summary":summary,
                    "path": pdf_path,
                    "regulator" : regulator,
                }
            circular_response = {
                "content":{
                "circular_metadata":metadta_dic,
                },
                "content_type": "DzCircularUiComponent",
            }
            return jsonify(circular_response)
        except Exception as e:
            logger.error(f"[Circular] Error occurred: {e}", exc_info=True)
            try:
                session = kwargs["session"]
                cfg = kwargs["cfg"]
                regulators = get_regulators(session,cfg)
                public_regulators = cfg.get("PUBLIC_REGULATORS", [])
                # Split regulators string by "', '" to get list of regulator names
                regulators_list = regulators.split("', '")
                if public_regulators and any(r.lower() in [pr.lower() for pr in public_regulators] for r in regulators_list):
                    return handle_textdb_failure(kwargs)
            except Exception as fallback_error:
                logger.error(f"[Circular] Error in fallback handling: {fallback_error}")
                
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {"asstresponse": "Circular not processed yet or an error occurred"},
        })

    @trace
    def build_vector_DB(self: "Circular", circular_id) -> None:
        logger.info(f"[Circular] circular_id: {circular_id}")
        regulator_name = self.text_db.execute_query(f"""select regulator from docmeta where id = '{circular_id}'""")[0]['regulator']
        self.session["regulator"] = regulator_name
        results = self.text_db.execute_query(f"""SELECT id FROM doctext WHERE id LIKE '{str(circular_id)}-%-%';""")
        doc_ids = [i['id'] for i in results]
        logger.info(doc_ids)
        try:
            subset_embeddings,subset_text,subset_metadata  = self.vector_db.get_sub_dataset(doc_ids= doc_ids,regulator_name=regulator_name)
            self.session["metadatas_subset"] = subset_metadata
            self.session["texts_subset"] = subset_text
            self.session["circularqa_id"] = circular_id
            logger.info("text subset in session...", self.session["texts_subset"])
            self.session["text_embeddings_subset"] = subset_embeddings
            
        except Exception as e:
            logger.error(f"[Circular] Error in build_vector_DB: {e}", exc_info=True)


    def __init__(self: "Circular", rule, methods,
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
        self.text_db = kwargs.get("text_db")
        self.session = kwargs["session"]
        self.action = kwargs["action"]
        self.changes = kwargs["changes"]
        self.references = kwargs["references"]
        self.app = kwargs["app"]
        self.vector_db = kwargs.get("vector_db", None)
        self.session = kwargs["session"]
        self.audit = kwargs["audit"]


        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
