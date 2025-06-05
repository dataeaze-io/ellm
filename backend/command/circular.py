"""Module for Circular command functionality."""


from datetime import datetime
from typing import Mapping, Optional, Sequence
import json
import logging
from flask import jsonify

from backend.core.command import DZCommand
from backend.non_functional_block.rbac.access_required import access_required
from backend.utils.tracer import trace
from backend.utils.get_regulators import get_regulators
logger = logging.getLogger(__name__)
from backend.license_manager.billing_spike_guard import BillingSpikeException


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
                regulator_list = ["rbi"]
                regulators = "', '".join(regulator_list)
        else:
            if "topics" not in self.session:
                self.session["topics"] = None
                regulator_list = ["rbi"]
                regulators = "', '".join(regulator_list)
            else:
                regulator_list = self.session["topics"]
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
        return regulators

    @access_required()
    @trace
    def run(self: "Circular", context_document: Optional[str] = None, context_date: Optional[str] = None,
            **kwargs: Mapping) -> jsonify:
        try:
            self.text_db = kwargs["text_db"]
            self.session = kwargs["session"]
            regulators = get_regulators(self.session)
            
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
            pdf_id = metadatas[0]["meta"]["id"]
            self.session["document_id"] = pdf_id            
            self.build_vector_DB(circular_id=pdf_id)
            pdf_path = f"{domain}/pdf/{pdf_id!s}"
            circular_number = metadatas[0]["meta"]["table_circular_number"]
            subject = metadatas[0]["meta"]["subject"]
            self.session["subject"]=subject
            audit_result = self.audit.audit_access({"document_id":pdf_id,"subject":subject},use_function_name_as_class_name=False)
            if not audit_result:
                    return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content": {
                                "asstresponse": "Usage limit exceeded. Upgrade your plan ."
                            },
                        }
                    )
            date = metadatas[0]["meta"]["date"]
            regulator  = metadatas[0]["regulator"]
            regulator = regulator.upper()
            self.session["regulator"]  = regulator

            try:
                summary = metadatas[0]["meta"]["summary"]
            except Exception:
                summary = None
            metadta_dic = {
                    "name":circular_number,
                    "date":date,
                    "subject":subject,
                    "summary":summary,
                    "path": pdf_path,
                    "regulator" : regulator,
                }
            action_response = self.action.run(context_document, context_date,**kwargs)
            references_response = self.references.run(context_document, context_date, **kwargs)
            changes_response = self.changes.run(context_document, context_date, **kwargs)
            action_response_str = action_response.data.decode("utf-8")
            references_response_str = references_response.data.decode("utf-8")
            changes_response_str = changes_response.data.decode("utf-8")
            action_response_json = json.loads(action_response_str)
            references_response_json = json.loads(references_response_str)
            changes_response_json = json.loads(changes_response_str)
            circular_response = {
                "content":{
                "circular_metadata":metadta_dic,
                "action" :  action_response_json,
                "changes": changes_response_json,
                "references": references_response_json,
                },
                "content_type": "DzCircularUiComponent",
            }
            return jsonify(circular_response)

        except BillingSpikeException as e:
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {
                    "asstresponse": str(e),
                }
            })
            
        except KeyError:
            logger.error("KeyError occurred while processing Circular command", exc_info=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Circular not processed yet"},
                        },
                        )

        except Exception as e:
            logger.error(f"Error in Circular command: {e}", exc_info=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Circular not processed yet"},
                        },
                    )

    def build_vector_DB(self: "Circular", circular_id) -> None:
        print("circular_id",str(circular_id),flush=True)
        regulator_name = self.text_db.execute_query(f"""select regulator from docmeta where id = '{circular_id}'""")[0]['regulator']
        self.session["regulator"] = regulator_name
        results = self.text_db.execute_query(f"""SELECT id FROM doctext WHERE id LIKE '{str(circular_id)}-%-%';""")
        doc_ids = [i['id'] for i in results]
        print(doc_ids,flush=True)
        try:
            subset_embeddings,subset_text,subset_metadata  = self.vector_db.get_sub_dataset(doc_ids= doc_ids,regulator_name=regulator_name)
            self.session["metadatas_subset"] = subset_metadata
            self.session["texts_subset"] = subset_text
            self.session["circularqa_id"] = circular_id
            print("text subset in session...",self.session["texts_subset"],flush=True)
            self.session["text_embeddings_subset"] = subset_embeddings
            
        except Exception as e:
            logger.error(f"Error in build_vector_DB: {e}", exc_info=True)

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
