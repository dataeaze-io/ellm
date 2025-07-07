"""Module for Chat Bot functionality."""

import importlib
import io
from datetime import datetime
from typing import Mapping
import hashlib
import os
import time
import pandas as pd
from io import BytesIO
from dynaconf import Dynaconf
from flask import Flask, Response, jsonify, request, send_file, session
from flask_swagger_ui import get_swaggerui_blueprint
import json
import toml
from threading import Thread
import uuid
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pytz
import base64
import random
from sqlmodel import Session
from typing import Union
import logging
from typing import Optional, Tuple, List, Dict
import re
import fitz
from rapidfuzz import fuzz
from PIL import Image
import subprocess
import xxhash
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from backend.core.chatbot import DzChatBot
from backend.core.handler import (
    command_handler,
    embedding_handler,
    generator_handler,
    graphdb_handler,
    relationaldb_handler,
    vectordb_handler,
    workflow_handler,
    userdb_handler
)
from backend.functional_blocks.rag_handler import DZRAGHandler
from backend.non_functional_block.chat_history.llm_chat_history import DZChatHistory
from backend.license_manager.license_manager import LicenseManager
from backend.non_functional_block.data_pipeline.document.document_statedb_manager import DocumentStatedbManager
from backend.non_functional_block.data_pipeline.regulator.regulator_node_creator import RegulatorNodeCreator
from backend.non_functional_block.data_pipeline.regulator.regulator_edge_creator import RegulatorEdgeCreator
from backend.non_functional_block.data_pipeline.core.handler import (
    data_loader_handler, prompt_processor_handler,
    node_resolver_handler,
    prompt_factory_handler,
    get_connector_handler,
    get_file_processor_handler
)
from backend.non_functional_block.browse.browse_wrapper import (
    DZDocumentBrowse,
)

from backend.non_functional_block.rbac.rbac_wrapper import RbacManagerWrapper
from backend.non_functional_block.rbac.access_required import api_access_required
from backend.non_functional_block.doc_comparator.doc_compare_wrapper import CompareDocWrapper
from backend.non_functional_block.doc_comparator.doc_compare_handler import CompareDocHandler
from backend.non_functional_block.user_management.user_management_handler import DZUserManagementHandler

class DZCompliEazeChatBot(DzChatBot):
    """Class representing the chatbot functionality."""

    def __init__(
        self: "DZCompliEazeChatBot",
        config: Dynaconf,
        session: session,
        app: Flask,
        meter: object,
        auth_handler: object,
        audit:str
    ) -> None:
        """Initialize the DZChatBot.

        Args:
        ----
            config (Dynaconf): Configuration object.
            session (session): Session object.
            app (Flask): Flask application instance.
            meter (object): Metering object.
            auth_handler (object): Authentication object.

        Returns:
        -------
            None

        """
        self.app = app
        self.session = session
        self.cfg = config
        self.upload_cfg = toml.load(self.cfg['UPLOAD_PIPELINE_CONFIG'])
        self.meter = meter
        self.audit = audit
        self.auth_handler = auth_handler
        self.license_manage = LicenseManager(config=config, session=self.session)
        self.connector = get_connector_handler(config=self.upload_cfg)
        self.processor = get_file_processor_handler(file_type='pdf', chunk_size=self.upload_cfg['CHUNK_SIZE'], chunk_overlap=self.upload_cfg['CHUNK_OVERLAP'], connector=self.connector)
        # self.processor = DocumentDataProcessor(chunk_size=self.upload_cfg['CHUNK_SIZE'], chunk_overlap=self.upload_cfg['CHUNK_OVERLAP'], connector=self.connector)
        
        if not config["DISABLE_QA_REF_CHANGES"]:
            self.embedding_model = embedding_handler(config=self.cfg)
            self.vector_db = vectordb_handler( config=self.cfg, embedding=self.embedding_model)
            self.graph_db = graphdb_handler(config=self.cfg)
        else:
            print("Skpping the init of vectordb, graphdb, emebdding model for SAAS", flush = True)
        self.embedding_model = None
        self.vector_db = None
        self.graph_db = None
        self.text_db = relationaldb_handler(config=self.cfg)
        self.user_db = userdb_handler(config=self.cfg)
        self.generator = generator_handler(config=self.cfg, text_db=self.text_db, user_db = self.user_db)
        self.statedb_manager = DocumentStatedbManager(text_db=self.text_db, processor=self.processor, config_data_ingestion=self.upload_cfg, connector=self.connector)
        self.rag = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db,
        )
        self.node_creator = RegulatorNodeCreator(textdb=self.text_db)
        self.edge_creator = RegulatorEdgeCreator(graph_db=self.graph_db)
        self.node_resolver = node_resolver_handler(config=self.upload_cfg, text_db=self.text_db)
        self.prompt_factory = prompt_factory_handler(config=self.upload_cfg)
        self.prompt_processor = prompt_processor_handler(config=self.upload_cfg, generator=self.generator, prompts=self.prompt_factory.get_prompts(), connector=self.connector,statedb_manager=self.statedb_manager)
        self.data_loader = data_loader_handler(config=self.upload_cfg,
                                          statedb_manager=self.statedb_manager,
                                          embedding_model=self.embedding_model,
                                          data_ingestion_config=self.upload_cfg,
                                          app_platform_config=self.cfg,
                                          node_creator=self.node_creator,
                                          edge_creator=self.edge_creator,
                                          node_resolver=self.node_resolver,
                                          prompt_processor=self.prompt_processor,connector=self.connector,vector_db=self.vector_db)

        self.register_routes()
        self.rbac_manager = RbacManagerWrapper(
            app = self.app,
            session=self.session,
            cfg=self.cfg,
            user_db=self.user_db
        )
        # self.audit = DZLLMAuditManager(user_db=self.user_db,cfg=self.cfg,session=session)
        self.browse = DZDocumentBrowse(cfg=self.cfg,
                                       app=self.app,
                                        session=session,
                                        audit=self.audit)
        self.user_management_handler = DZUserManagementHandler(cfg=self.cfg,session=self.session, user_db=self.user_db)

        self.register_commands(
            auth_handler=self.auth_handler,
            generator=self.generator,
            graph_db=self.graph_db,
            vector_db=self.vector_db,
            session=self.session,
            meter=self.meter,
            rag=self.rag,
            cfg=self.cfg,
            app=self.app,
            text_db=self.text_db,
            license_manage=self.license_manage,
            audit=self.audit,
        )
    
        self.chat_history = DZChatHistory(cfg=self.cfg, user_db=self.user_db, app=app, session=self.session, circular_obj =self.commands.get("circular"))
        self.register_command_routes()
        self.doc_compare_wrapper = CompareDocWrapper(session=self.session, app=self.app, cfg=self.cfg, text_db=self.text_db,comparedoc_obj =self.commands.get("comparedoc"),user_db=self.user_db)
        self.doc_compare_handler = CompareDocHandler(text_db=self.text_db,comparedoc_obj =self.commands.get("comparedoc"), cfg = self.cfg,user_db=self.user_db,session=self.session)

        # Initialize an agent
        self.agent_worflow = workflow_handler(
            config=self.cfg,
            commands=self.commands,
            generator=self.generator,
            vector_db=self.vector_db,
            graph_db=self.graph_db,
            text_db=self.text_db,
            session=self.session,
            rag=self.rag,
            cfg=self.cfg,
            embedding_model=self.embedding_model,
            meter=self.meter,
            audit=self.audit
        )

    def register_commands(self: "DZCompliEazeChatBot", **kwargs: Mapping) -> None:
        """Register commands in the chatbot application.

        Args:
        ----
            self (DZCompliEazeChatBot): Instance of the chatbot.
            **kwargs (Mapping): Any other parameters.

        Returns:
        -------
            None

        """
        self.commands = {
            "action": command_handler(
                "action", rule="/action", methods=["GET", "POST"], **kwargs,
            ),
            "changes": command_handler(
                "changes", rule="/changes", methods=["GET", "POST"], **kwargs,
            ),
            "chat": command_handler("chat"),
            "checklist": command_handler("checklist"),
            "compliance": command_handler("compliance", **kwargs),
            "help": command_handler("help"),
            "info": command_handler("info"),
            "new": command_handler("new"),
            "references": command_handler(
                "references", rule="/references", methods=["GET", "POST"], **kwargs,
            ),
            "question": command_handler(
                "question", rule="/question", methods=["GET", "POST"], **kwargs,
            ),
            "search": command_handler("search"),
            "circularqa": command_handler("circularqa"),
            "comparedoc": command_handler("comparedoc"),
        }
        self.commands["circular"] = command_handler(
            "circular",
            rule="/circular",
            methods=["GET", "POST"],
            action=self.commands["action"],
            changes=self.commands["changes"],
            references=self.commands["references"],
            **kwargs,
        )

    def register_command_routes(self: "DZCompliEazeChatBot") -> None:
        """Register routes for commands in the chatbot application.

        Parameters
        ----------
            self (DZCompliEazeChatBot): Instance of the chatbot.

        Returns
        -------
            None

        """
        self.command_routes = {
            "action": [],
            "changes": ["explanation"],
            "chat": [],
            "checklist": [],
            "compliance": [],
            "help": [],
            "info": [],
            "new": [],
            "references": [],
            "question": [],
            "search": [],
            "circularqa": [],
        }

        for command, routes in self.command_routes.items():
            if len(routes) > 0:
                for route_name in routes:
                    full_import_path = f"backend.command.{command}"
                    command_class = getattr(
                        importlib.import_module(full_import_path), command.capitalize(),
                    )
                    route = getattr(
                        command_class(
                            graph_db=self.graph_db,
                            cfg=self.cfg,
                            generator=self.generator,
                            text_db=self.text_db,
                            audit = self.audit
                        ),
                        route_name,
                    )

                    self.app.add_url_rule(
                        f"/{route_name}",
                        f"{route_name}",
                        route,
                        methods=["GET", "POST"],
                    )
        self.SWAGGER_URL = '/swagger'
        self.API_URL = f'{self.cfg["DOMAIN"]}swagger.json'
        self.swaggerui_blueprint = get_swaggerui_blueprint(
            self.SWAGGER_URL,
            self.API_URL,
            config={
                'app_name': "complieaze"
            }
        )
        self.app.register_blueprint(self.swaggerui_blueprint, url_prefix=self.SWAGGER_URL)

    def register_routes(self: "DZCompliEazeChatBot") -> None:
        """Register routes for the Flask application.

        Args:
        ----
            None

        Returns:
        -------
            None

        """
        # self.app.route("/get_response", methods=["GET", "POST"])(self.license_manage.license_validator(
        #     self.auth_handler.login_required(self.get_response)
        # ))
        self.app.route("/get_response", methods=["GET", "POST"])(
            self.auth_handler.login_required(self.get_response)
        )
        # self.app.route("/get_response", methods=["GET", "POST"])(self.auth_handler.login_required(self.get_response))
        self.app.route("/pdf/<id>", methods=["GET"])(
            self.auth_handler.login_required(self.get_pdf),
            # self.get_pdf
        )
        self.app.route("/upload_doc/upload_file_type", methods=["POST"])(self.upload_file_type)
        self.app.route("/upload_doc", methods=["POST","GET"])(api_access_required()(self.upload_docs))
        self.app.route("/get_topic", methods=["POST"])(self.topic_list)
        self.app.route("/get_regulator")(self.get_regulator)
        self.app.route("/upload_doc/get_excel_sheetname", methods=["POST",'GET'])(self.get_excel_sheetname)
        self.app.route("/upload_doc/get_excel_sheet_columns", methods=["POST",'GET'])(self.get_excel_sheet_columns)

        self.app.route("/check_status")(self.check_status)
        self.app.route("/download_excel", methods=["POST"])(self.download_excel)
        self.app.route("/swagger.json", methods=["GET"])(self.swagger)
        self.app.route("/highlight_span", methods=["POST","GET"])(self.get_highlight_page_route)
        if self.cfg['DEPLOYMENT'] == 'SAAS':
            self.app.route("/session_validation", methods=["GET"])(self.session_validation)

    def swagger(self):
        with open(self.cfg["SWAGGER_FILE"], 'r') as f:
            return jsonify(json.load(f)) 
        


    def session_validation(self):
        if "session_token" in self.session:
            is_active = self.user_management_handler.is_session_active(
                user_name=self.session.get("email").lower()
            )            
            if is_active:
                return jsonify({"status": True}), 200
            else:
                return jsonify({"status": False,"reason": "session_cleared"}), 200
        else:
            return jsonify({"status": False,"reason": "session_cleared"}), 200
            
    def process_document(self, file_content, pdf_id, subject, date, command, task_id, user_name, custom_regulator_name, file_info,file_extension):
        try:
            destination_folder = self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["DESTINATION_FOLDER_PATH"] + "/" + self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]
            file_path = [os.path.join(destination_folder, f"{pdf_id}"+f"{file_extension}")]
            self.connector.save_pdf(file_content, file_path[0])
            ist_timezone = pytz.timezone('Asia/Kolkata')
            current_time_ist = datetime.now(ist_timezone)
            checklist_timestamp = current_time_ist.strftime('%d-%m-%Y %H:%M:%S')
            metadata = [{"id": pdf_id, "subject": subject, "date": date, "regulator_document_type": "upload_doc", "document_uploader": user_name, "checklist_timestamp": checklist_timestamp}]
            if file_info is not None:
                metadata[0].update(file_info)
            self.text_db.update_upload_status(task_id,"processing",metadata[0])
            if self.upload_cfg["DESTINATION_TYPE"] == "AZURESTORE":
                file_path = [self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"] + "/" + pdf_id + ".pdf"]
            
            start_time = time.time()
            print("Start time for run method : ", start_time, flush=True)
            self.data_loader.run(files_to_be_processed=file_path, metas_to_be_processed=metadata, custom_regulator_name=custom_regulator_name, file_info=file_info)
            end_time= time.time()
            print("End time for run method : ",end_time, flush=True)
            processing_time = end_time - start_time
            process_time = {"processing_time":processing_time}
            self.text_db.update_metadata(id=pdf_id,updates=process_time, regulator=custom_regulator_name)
            print(f"Processing time for run method for documet {pdf_id}: ", end_time - start_time, flush=True)
            # existing_query = """SELECT * from docmeta where id=:pdfid"""
            # params = {'pdfid': pdf_id}
            status = {"status":"completed"}
            self.text_db.update_metadata(id=pdf_id,updates=status, regulator=custom_regulator_name)
            # results = self.text_db.execute_query(query=existing_query, params=params)
            # print("doc result", results,
            self.text_db.update_upload_status(task_id,"completed",metadata[0])

        except Exception as e:
            self.text_db.update_upload_status(task_id,"failed",{'id':pdf_id,'error':str(e)})

    def check_status(self):

        # pdf_id = request.args.get('pdf_id')
        # print(pdf_id, flush=True)
        # existing_query = """SELECT * from docmeta where id=:pdfid"""
        # params = {'pdfid': pdf_id}
        # results = self.text_db.execute_query(query=existing_query, params=params)
        # # print(results, flush=True)
        # if len(results) > 0 and results[0]['meta'].get('auditor_checklist', None) is not None:
        #     subject = results[0]['meta']['subject']
        #     auditors_checklist = results[0]['meta']['auditor_checklist']
        #     pdf_path = f"{self.cfg['DOMAIN']}pdf/{pdf_id}"
        #     command = self.commands.get("action")
        #     res = command.response_jsonify((auditors_checklist, subject, pdf_path))
        #     return res, 200
        # else:
        #     return jsonify({"status": "processing"}), 202

        task_id = request.args.get('task_id')
        status_info = self.text_db.check_upload_status(task_id)
        if len(status_info) > 0:
            if status_info[0]['status'] == 'completed':
                # pdf_id = status_info[0]['meta']['id']
                # auditors_checklist = status_info[0]['meta'].get('auditor_checklist')
                subject = status_info[0]['meta'].get('subject')
                # pdf_path = f"{self.cfg['DOMAIN']}pdf/{pdf_id}"
                # command = self.commands.get("action")
                # res = command.response_jsonify((auditors_checklist, subject, pdf_path))
                res = jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"title": subject},
                        },
                        )
                return res, 200

            elif status_info[0]['status'] == 'failed':
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Error processing document, please try again later"},
                        },
                        ), 500

            else:
                return jsonify({"status": "processing"}), 202
        else:
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Error processing document, please try again later"},
                        },
                        ), 404

    def upload_docs(self):

        try:
            subject = request.form.get("subject")
            date = request.form.get("date", "")
            custom_regulator_name = request.form.get("regulator", "")
            custom_regulator_name = custom_regulator_name.replace(" ", "_").lower()
            print("presetdate:-", date,type(date),len(date),"custom_regulator_name",custom_regulator_name, flush=True)
            if len(date)==0:
                date = pytz.timezone('Asia/Kolkata')
                current_time_ist = datetime.now(date)
                date = current_time_ist.strftime('%d-%m-%Y')
            elif "/" in date:
                date = date.replace("/","-")
            # else:
            #     # Trim the part within parentheses
            #     date_string = date.split(' (')[0]
            #     # Define the time zone
            #     timezone = pytz.timezone('Asia/Kolkata')
            #     # Parse the date string to a datetime object
            #     date_format = '%a %b %d %Y %H:%M:%S GMT%z'
            #     date_obj = datetime.strptime(date_string, date_format)
            #     # Convert to desired format
            #     date = date_obj.strftime('%d-%m-%Y')
            print("setdate:-", date,type(date),len(date), flush=True)
            
            if 'file' not in request.files:
                return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content":{"asstresponse": "No file part in the request"},
                            },
                            ), 400
            
            file = request.files['file']
            
            if file.filename == '':
                return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content":{"asstresponse": "No file selected for uploading"},
                            },
                            ), 400
            
            if not file.filename.lower().endswith(('.pdf', '.xls', '.xlsx')):
                return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content":{"asstresponse": "Only PDF, EXCEL files are allowed"},
                            },
                            ), 400
            
            if file.filename.lower().endswith(('.xls', '.xlsx')):
                custom_regulator_name = request.form.get("selected Regulator", "")
                custom_regulator = [i.replace(" ", "_").lower() for i in custom_regulator_name.split(",")]
                prefixed_values = [item for item in custom_regulator if item != "internal_guidelines" and item.endswith("internal_guidelines")]
                selected_value = random.choice(prefixed_values) if prefixed_values else "internal_guidelines"
                custom_regulator_name = selected_value#custom_regulator_name.replace(" ", "_").lower()
                self.statedb_manager.processor = get_file_processor_handler(file_type='excel', connector=self.connector)
                file_info = request.form.get("file_info")
                file_info=json.loads(file_info)
                upload_type = "excel"#request.form.get("documentType")
                file_info.update({"upload_type":str(upload_type)})
                file_info.update({"header_row_no":int(file_info['header'])-1})
                print("file_info",file_info,flush=True)
            else:
                file_info=None
            file_content = file.read()
            hash_object = hashlib.sha256()
            hash_object.update(file_content)
            pdf_id = hash_object.hexdigest()
            if self.cfg['DEPLOYMENT'] == 'SAAS':
                username = self.session.get("email").lower()
                pdf_id = f"{pdf_id}_{username}" 
            file_extension = Path(file.filename.lower()).suffix
            file.seek(0)  # Reset the file pointer to the beginning
            task_id = str(uuid.uuid4())
            existing_query = """SELECT * from docmeta where id=:pdfid"""
            params = {'pdfid': pdf_id}
            results = self.text_db.execute_query(query=existing_query, params=params)
            command = self.commands.get("action")
            user_name = self.session["user_name"]
            
            print("from chatbot - subscription id: ",self.session["subscription_id"], flush=True)
            print("from chatbot - subscription_plan_id: ",self.session["subscription_plan_id"], flush=True)
            print("from chatbot - textdb and type of text db : ", self.text_db, type(self.text_db), flush=True)
            self.generator.set_subscription_id(self.session["subscription_id"])
            self.generator.set_subscription_plan_id(self.session["subscription_plan_id"])
            self.generator.set_textdb(self.text_db)

            if len(results) > 0 and results[0]['meta'].get('auditor_checklist', None) is not None:
                subject = results[0]['meta']['subject']
                auditors_checklist = results[0]['meta']['auditor_checklist']
                pdf_path = f"{self.cfg['DOMAIN']}pdf/{pdf_id}"
                checklist_creation_date = results[0]["meta"].get("checklist_timestamp","No Date")
                res = command.response_jsonify((auditors_checklist, subject, pdf_path, checklist_creation_date, pdf_id))
                self.audit.audit_access({"document_id":pdf_id,"subject":subject},use_function_name_as_class_name=True)
                return res, 200
            else:
                response = jsonify({"message": "Document upload accepted. You will be notified when the processing is complete.","taskID":task_id})
                # response = jsonify({"message": "Document upload accepted. You will be notified when the processing is complete.","pdf_id":pdf_id})
                self.text_db.create_upload_entry(task_id,"accepted",{'id':pdf_id})
                process_thread = Thread(target=self.process_document, args=(file_content, pdf_id, subject, date, command, task_id, user_name, custom_regulator_name, file_info, file_extension))
                process_thread.start()
                
                return response, 202
        except Exception:
            return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content":{"asstresponse": "Unknown Exception, please try again later."},
                            },
                            ), 400
        
    def get_excel_sheetname(self):
        if 'file' not in request.files:
            return jsonify({'error': 'No file part in the request'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        try:
            # Read the uploaded file into a Pandas ExcelFile object
            excel_file = pd.ExcelFile(BytesIO(file.read()))

            # Get the sheet names
            sheet_names = excel_file.sheet_names

            return jsonify({'sheet_names': sheet_names}), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    def get_excel_sheet_columns(self):
        # Check if a file is included in the request
        if 'file' not in request.files:
            return jsonify({'error': 'No file part in the request'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        # Check if sheet_name is provided
        sheet_name = request.form.get('sheet_name')
        if not sheet_name:
            return jsonify({'error': 'No sheet_name provided'}), 400

        # Check if row_header_no is provided and valid
        row_header_no = request.form.get('header')
        if not row_header_no:
            return jsonify({'error': 'No header provided'}), 400
        
        try:
            row_header_no = int(row_header_no) - 1
        except ValueError:
            return jsonify({'error': 'header must be an integer'}), 400

        try:
            # Read the uploaded Excel file into a DataFrame
            excel_file = pd.ExcelFile(BytesIO(file.read()))
            
            # Ensure the sheet exists
            if sheet_name not in excel_file.sheet_names:
                return jsonify({'error': f'Sheet "{sheet_name}" not found in the file'}), 400

            # Read the sheet without setting a header
            df = pd.read_excel(excel_file, sheet_name=sheet_name, header=None)
            
            # Ensure the row_header_no is within valid range
            if row_header_no >= len(df):
                return jsonify({'error': 'Invalid header: Exceeds total number of rows'}), 400

            # Extract column names from the specified row
            df.columns = df.iloc[row_header_no].astype(str)
            df = df[row_header_no + 1:].reset_index(drop=True)  # Remove the header row from data
            
            # Get the column list
            columns = df.columns.tolist()
            
            # Check if all columns are "nan"
            if all(col.lower() == "nan" for col in columns):
                return jsonify({'error': 'Invalid header row: Please select a correct header row to get column names.'}), 400
            
            columns = [col for col in columns if col != "nan"]

            if any(str(col).startswith("Unnamed") for col in columns):
                return jsonify({'error': 'Invalid format: Some columns are unnamed. Ensure the specified header row contains valid column names.'}), 400

            return jsonify({'columns': columns}), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500
        
    def upload_file_type(self):
        if 'file' not in request.files:
            return jsonify({'error': 'No file part'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400

        # Get the MIME type from the uploaded file
        file_mime_type = file.mimetype

        allowed_mime_types = {
            'application/pdf': 'pdf',
            'application/vnd.ms-excel': 'excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'excel'
        }

        file_type = allowed_mime_types.get(file_mime_type)

        if file_type:
            return jsonify({'file_type': file_type}), 200
        else:
            return jsonify({'error': 'Invalid file type'}), 400
        

    def __download_rcm_excel(self, data, checklist_date, subject):
        all_data=[]
        for item in data:
            chapter_name = item["chapter_name"]
            if len(item["checklist"]) < 1:
                pass
            else:
                for result in item["checklist"]:
                    print("result",result,flush=True)
                    if "steps" in result:
                        result["Recommended AUDIT STEPS"] = "\n".join([f"{i+1}. {step}" for i, step in enumerate(result["steps"])])
                        del result["steps"]
                    else:
                        result["Recommended AUDIT STEPS"] = "Not Applicable"
                    result["Section/Title"] = chapter_name.upper()
                    print("result short_title",result['short_title'],flush=True)
                    result["Recommended CHECKLIST POINT"] = f"{result['short_title']}: {result['action_item']}"
                    del result["short_title"]
                    del result["action_item"]
                    all_data.append(result)
        # Initialize workbook and sheet
        wb = Workbook()
        ws = wb.active

        # Define styles
        bold_font = Font(bold=True, size=12)
        large_bold_font = Font(bold=True, size=14)
        wrap_alignment = Alignment(wrap_text=True, vertical="top", horizontal="left")  # Top alignment for text
        thin_border = Border(left=Side(style="thin"), right=Side(style="thin"),
                            top=Side(style="thin"), bottom=Side(style="thin"))
        header_fill = PatternFill(start_color="E6E6E6", end_color="E6E6E6", fill_type="solid")

        # File details at the top
        file_details = [
            ["Disclaimer:", "This report was generated by AI"], 
            ["", ""],
            ["Subject", subject],
            ["Date of checklist generation", checklist_date],
            ["", ""],
        ]

        # Write file details at the top
        row_offset = 1  # Start from row 1
        for row_index, row_data in enumerate(file_details, start=row_offset):
            for col_index, value in enumerate(row_data, start=1):
                cell = ws.cell(row=row_index, column=col_index, value=value)
                cell.font = large_bold_font
                cell.alignment = wrap_alignment
                if col_index == 1:  # Apply border only to the first column
                    cell.border = Border(left=Side(style="thin"), right=Side(style="thin"),
                                        top=Side(style="thin") if row_index == row_offset else None,
                                        bottom=Side(style="thin") if row_index == row_offset + len(file_details) - 1 else None)

        # Extract headers if data exists
        if all_data:
            all_headers = list(all_data[0].keys())
            
            # Dynamically determine column order
            # If specific columns exist, prioritize them, otherwise use all available columns
            first_columns = ["Section/Title"]
            last_columns = ["Recommended CHECKLIST POINT", "Recommended AUDIT STEPS"]
            
            # Filter existing first columns
            existing_first = [h for h in first_columns if h in all_headers]
            # Filter existing last columns
            existing_last = [h for h in last_columns if h in all_headers]
            # Get middle columns (all other columns that aren't in first or last)
            middle_columns = [h for h in all_headers if h not in existing_first + existing_last]
            
            # Create final ordered headers
            ordered_headers = existing_first + middle_columns + existing_last
        else:
            # Fallback for empty data
            ordered_headers = ["Section/Title", "Recommended CHECKLIST POINT", "Recommended AUDIT STEPS"]

        # Adjust header row position after file details
        header_start_row = row_offset + len(file_details)

        # Write headers
        for col_idx, header in enumerate(ordered_headers, start=1):
            cell = ws.cell(row=header_start_row, column=col_idx, value=header)
            cell.font = bold_font
            cell.border = thin_border
            cell.fill = header_fill
            cell.alignment = wrap_alignment

        # Write data rows
        row_index = header_start_row + 1
        section_tracker = {}
        
        # Default row height for data rows (minimum height to ensure text visibility)
        default_row_height = 60
        
        # Determine column widths based on content type
        # This dictionary maps column names to their width - will be updated dynamically
        column_widths = {}
        
        # Calculate approximate content length for each column to determine widths
        for header in ordered_headers:
            # Set initial width based on header length
            header_length = len(str(header))
            column_widths[header] = max(20, header_length * 1.2)  # Base width on header length, minimum 20
            
            # Analyze content in this column to estimate width needed
            if all_data:
                max_content_length = 0
                for row_data in all_data:
                    content = str(row_data.get(header, ""))
                    # For multi-line content, get the longest line
                    if "\n" in content:
                        longest_line = max(content.split("\n"), key=len)
                        content_length = len(longest_line)
                    else:
                        content_length = len(content)
                    max_content_length = max(max_content_length, content_length)
                
                # Adjust column width based on content
                # Limit width to reasonable maximum while ensuring text is visible
                if max_content_length > 0:
                    # Scale factor: characters to column width units (approximate)
                    # For columns with shorter text, use more width per character
                    if max_content_length < 20:
                        scale_factor = 1.5
                    elif max_content_length < 50:
                        scale_factor = 1.2
                    else:
                        scale_factor = 1.0
                    
                    estimated_width = min(100, max(20, max_content_length * scale_factor))
                    column_widths[header] = max(column_widths[header], estimated_width)

        # Process all data rows
        for row_data in all_data:
            # Set row height
            ws.row_dimensions[row_index].height = default_row_height
            
            section_title = row_data.get("Section/Title", "")

            # Track the first occurrence of each section title
            if section_title in section_tracker:
                section_tracker[section_title]["count"] += 1
            else:
                section_tracker[section_title] = {"start_row": row_index, "count": 1}

            # Write each cell in the row
            for col_idx, header in enumerate(ordered_headers, start=1):
                value = row_data.get(header, "")  # Default empty if missing
                if isinstance(value, list):
                    value = "\n".join(value)
                    
                cell = ws.cell(row=row_index, column=col_idx, value=value)
                cell.alignment = wrap_alignment
                cell.border = thin_border
                
                # Adjust row height based on text content if needed
                if value and "\n" in str(value):
                    lines = str(value).count("\n") + 1
                    needed_height = max(default_row_height, lines * 15)  # 15 points per line approx
                    if needed_height > ws.row_dimensions[row_index].height:
                        ws.row_dimensions[row_index].height = needed_height
            
            row_index += 1

        # Merge "Section/Title" column for duplicate values if it exists in the headers
        if "Section/Title" in ordered_headers:
            section_col_idx = ordered_headers.index("Section/Title") + 1
            for section, data in section_tracker.items():
                if data["count"] > 1:  # If multiple occurrences, merge cells
                    start_row = data["start_row"]
                    end_row = start_row + data["count"] - 1
                    ws.merge_cells(start_row=start_row, start_column=section_col_idx, 
                                end_row=end_row, end_column=section_col_idx)

                    # Center align the merged cell
                    merged_cell = ws.cell(row=start_row, column=section_col_idx)
                    merged_cell.alignment = Alignment(vertical="center", horizontal="center")

        # Apply column widths based on calculated values
        for col_idx, header in enumerate(ordered_headers, start=1):
            col_letter = get_column_letter(col_idx)
            width = column_widths.get(header, 30)  # Default to 30 if not calculated
            ws.column_dimensions[col_letter].width = width

        return wb


    def download_excel(self: "DZCompliEazeChatBot"):
        json_output = request.json["json_output"]
        subject=request.json["title"]
        upload_type = request.json.get("upload_type")
        if upload_type in {"excel", "rcm"}:
            data = json_output['checklist']
            checklist_date = json_output['checklist_date']
            wb = self.__download_rcm_excel(data=data, checklist_date=checklist_date, subject=subject)
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)
            return send_file(output, download_name=f"{subject}.xlsx", as_attachment=True)
            
        data = json_output['checklist']
        checklist_date = json_output['checklist_date']
        all_data = []
        try:
            # Process the data
            for result in data:
                chapter_name = result["chapter_name"]
                if len(result["checklist"]) < 1:
                    # Append "Not Applicable" row if checklist is empty
                    all_data.append({
                        "Section/Title": chapter_name.upper(),
                        "Clause/Sub Clause of regulation": "Not Applicable",
                        "Recommended CHECKLIST POINT": "Not Applicable",
                        "Recommended AUDIT STEPS": "Not Applicable",
                    })
                else:
                    for item in result["checklist"]:
                        if "steps" in item:
                            item["Recommended AUDIT STEPS"] = "\n".join([f"{i+1}. {step}" for i, step in enumerate(item["steps"])])
                        else:
                            item["Recommended AUDIT STEPS"] = "Not Applicable"
                        item["Section/Title"] = chapter_name.upper()
                        item["Recommended CHECKLIST POINT"] = f"{item['short_title']}: {item['action_item']}"
                        if "text_span" not in item:
                            item["text_span"] = "Not Applicable"
                        else:
                            item["Clause/Sub Clause of regulation"] = item["text_span"]
                        all_data.append(item)

            wb = Workbook()
            ws = wb.active

            # Define styles
            large_bold_font = Font(bold=True, size=14)  # Larger font for file details and headers
            medium_bold_font = Font(bold=True, size=12)
            medium_font = Font(size=12)
            wrap_alignment = Alignment(wrap_text=True, vertical="center")
            center_top_alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)

            # Define border styles
            thin_border = Border(left=Side(style="thin"),
                                right=Side(style="thin"),
                                top=Side(style="thin"),
                                bottom=Side(style="thin"))

            thick_border = Border(left=Side(style="medium", color="000000"),
                                right=Side(style="medium", color="000000"),
                                top=Side(style="medium", color="000000"),
                                bottom=Side(style="medium", color="000000"))

            # Define fill color for header
            header_fill = PatternFill(start_color="E6E6E6", end_color="E6E6E6", fill_type="solid")

            file_name = subject
            # date = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
            date = checklist_date

            # Add File Name and Date rows
            file_details = [
                ["Disclaimer:", "This report was generated by AI"], 
                ["", ""],
                ["Subject", file_name],
                ["Date of checklist generation", date],
                ["", ""],
            ]

            for row_index, row_data in enumerate(file_details, start=1):
                for col_index, value in enumerate(row_data, start=1):
                    cell = ws.cell(row=row_index, column=col_index, value=value)
                    cell.font = large_bold_font
                    if col_index == 1:  # Only apply border to the first column
                        cell.border = Border(left=Side(style="thin"), right=Side(style="thin"),
                                            top=Side(style="thin") if row_index == 1 else None,
                                            bottom=Side(style="thin") if row_index == len(file_details) else None)

            # Add header row
            headers = ["Section/Title", "Clause/Sub Clause of regulation", "Recommended CHECKLIST POINT", "Recommended AUDIT STEPS"]
            ws.append(headers)
            for cell in ws[6]:
                cell.font = large_bold_font
                cell.border = thick_border
                cell.fill = header_fill
                cell.alignment = center_top_alignment

            # Add data rows and apply formatting
            for row in all_data:
                ws.append([row.get(header, "") for header in headers])

            # Set column widths
            ws.column_dimensions["A"].width = 40
            for col in ["B", "C", "D"]:
                ws.column_dimensions[col].width = 60

            # Apply formatting to all cells
            for row in ws.iter_rows(min_row=7, max_row=ws.max_row, min_col=1, max_col=4):
                for cell in row:
                    cell.border = thin_border
                    if cell.column == 1:  # If it's the first column
                        cell.alignment = center_top_alignment  # Apply center alignment
                        cell.font = medium_bold_font # Make the entire first column bold
                    else:
                        cell.alignment = wrap_alignment
                        cell.font = medium_font

            # Merge cells in "Section/Title" column
            current_value = None
            merge_start = 7
            for row in range(7, ws.max_row + 1):
                cell_value = ws.cell(row=row, column=1).value
                if cell_value != current_value:
                    if current_value is not None:
                        ws.merge_cells(start_row=merge_start, start_column=1, end_row=row-1, end_column=1)
                        merged_cell = ws.cell(row=merge_start, column=1)
                        merged_cell.alignment = center_top_alignment
                    current_value = cell_value
                    merge_start = row

            # Merge the last section if needed
            if merge_start < ws.max_row:
                ws.merge_cells(start_row=merge_start, start_column=1, end_row=ws.max_row, end_column=1)
                merged_cell = ws.cell(row=merge_start, column=1)
                merged_cell.alignment = center_top_alignment
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)

            # Return the output as a downloadable file
            return send_file(output, download_name=f"{subject}.xlsx", as_attachment=True)

        except Exception as e:
            print(f"Error is : {str(e)}", flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Something went wrong. Cant download the Excel."},
                        },
                        )

    def get_response(self: "DZCompliEazeChatBot") -> jsonify:
        """Handle user input and returns appropriate responses.

        Returns
        -------
            Response: JSON response containing the chatbot's response.

        """
        token = self.session["id_token"]
        token_expired = self.auth_handler.is_token_expired(token)
        print("is token_expired:",token_expired,flush=True)
        subscription_id = self.session.get("subscription_id")
        subscription_plan_id = self.session.get("subscription_plan_id")
        generator = generator_handler(config=self.cfg, text_db=self.text_db, user_db = self.user_db, subscription_id=subscription_id, subscription_plan_id=subscription_plan_id)
        if not token_expired:
            
            if "history" not in self.session:
                self.session["history"] = []
            if "mode" not in self.session:
                self.session["mode"] = "question"
            if "topic" not in self.session:
                self.session["topic"] = "global"
            if "topics" not in self.session:
                self.session["topics"] = None

            response = None
            files = None

            try:
                if self.session is None:
                    regulator_list = ["rbi"]
                elif "topics" not in self.session:
                    self.session["topics"] = None
                    regulator_list = ["rbi"]
                else:
                    regulator_list = self.session["topics"]
                    if regulator_list is None or len(regulator_list) == 0 :
                        regulator_list = ["rbi"]
                    else:
                        regulator_list = [ i.lower() for i in regulator_list]

                self.vector_db = vectordb_handler(self.cfg, self.embedding_model,regulator_list=regulator_list)
                username = self.session.get("email")
                lob_str = self.user_management_handler.get_user_lob(username)
                if lob_str:
                    self.session["user_lob"] = lob_str
                else:
                    self.session["user_lob"] = ""
                self.rag = DZRAGHandler(
                cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db,
            )

                self.agent_worflow = workflow_handler(
                    config=self.cfg,
                    commands=self.commands,
                    generator=generator,
                    vector_db=self.vector_db,
                    graph_db=self.graph_db,
                    text_db=self.text_db,
                    session=self.session,
                    rag=self.rag,
                    cfg=self.cfg,
                    embedding_model=self.embedding_model,
                    meter=self.meter,
                    audit = self.audit
                )
            except Exception as e:
                return f"error getting in new session: {e!s}"
            try:
                # Attempt to retrieve user_input from JSON
                if request.is_json:
                    data = request.get_json()
                    user_input = data.get("user_input")
                else:
                    # Fallback to form data
                    user_input = request.form.get("user_input")

                if not user_input:
                    raise ValueError("user_input not found in request data.")

                print("user_input:", user_input, flush=True)
                print("First character/element:", user_input[0], flush=True)
            except Exception as e:
                return jsonify({"error": f"Error getting user input: {str(e)}"}), 400

            if user_input[0] == "/":
                # user_input = user_input[1:].lower().split(" ")
                user_input = user_input[1:].strip().split(" ")
                if user_input[0].lower() == "circular" and len(user_input) == 1:
                    return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content": {
                                "asstresponse": f"The {user_input[0]} command is invalid.Please also provide the circular name after the command, such as: /circular DoR.REG/LIC.No.72/16.05.000/2023-24.",
                            },
                        },
                    )
                valid_commands = {
                    "action",
                    "changes",
                    "chat",
                    "checklist",
                    "compliance",
                    "help",
                    # "info",
                    "new",
                    "references",
                    "question",
                    "search",
                    "circular",
                    "comparedoc",
                }
                if user_input[0].lower() not in valid_commands:
                    return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content": {
                                "asstresponse": f"The {user_input[0]} command is invalid. Please enter a valid command from the provided list: [ /compliance, /question, /changes, /references, /action, /circular,  /comparedoc ].", # /info, 
                            },
                        },
                    )
                
                if user_input[0].lower()=="comparedoc":
                    document1 = request.files['file1']
                    document2 = request.files['file2']
                    doc1_name = document1.filename
                    doc2_name = document2.filename
                    result = self.upload_file(document1, document2, doc1_name, doc2_name)
                    if isinstance(result,tuple):  # or check tuple length
                        upload_status, doc1_id, doc2_id, document1_path, document2_path, task_id = result
                    else:
                        return result, 200                      
                    print(f"Upload Status: {upload_status}", flush=True)
                    print(f"Document 1 ID: {doc1_id}", flush=True)
                    print(f"Document 2 ID: {doc2_id}", flush=True)
                    print(f"Document 1 Path: {document1_path}", flush=True)
                    print(f"Document 2 Path: {document2_path}", flush=True)
                    files = f"Document 1 Path: {document1_path}, Document 2 Path: {document2_path}, doc1_id:{doc1_id},doc2_id:{doc2_id},doc1_name:{doc1_name},doc2_name:{doc2_name}, task_id:{task_id}"

                command = self.commands.get(user_input[0].lower())
                response = command.run(
                    user_input=user_input,
                    # generator=self.generator,
                    generator = generator,
                    session=self.session,
                    vector_db=self.vector_db,
                    cfg=self.cfg,
                    rag=self.rag,
                    graph_db=self.graph_db,
                    meter=self.meter,
                    text_db=self.text_db,
                    # rag_isg=self.rag_isg,
                    embedding_model=self.embedding_model,
                    audit =self.audit,
                    upload_cfg = self.upload_cfg,
                    files = files
                )

            elif self.session["mode"] == "circularqa":
                command = command_handler(self.session["mode"].capitalize())
                response = command.run(
                    user_input=user_input,
                    generator=generator,
                    session=self.session,
                    vector_db=self.vector_db,
                    cfg=self.cfg,
                    rag=self.rag,
                    embedding_model=self.embedding_model,
                    meter=self.meter,
                    text_db=self.text_db,
                    graph_db=self.graph_db,
                    audit = self.audit,
                    upload_cfg = self.upload_cfg,
                    files=files
                )

            elif self.cfg["AGENT"]["ENABLED"].lower() == "true":
                prompt = self.cfg["TEMPLATES"]["AGENT_PROMPT_TEMPLATE"]
                response = self.agent_worflow.execute(user_query=user_input, prompt=prompt)

            elif self.session["mode"] == "search":
                command = command_handler(self.session["mode"].capitalize())
                response = command.run(
                    user_input=user_input,
                    generator=generator,
                    session=self.session,
                    vector_db=self.vector_db,
                    cfg=self.cfg,
                    rag=self.rag,
                    embedding_model=self.embedding_model,
                    meter=self.meter,
                    text_db=self.text_db,
                    audit = self.audit,
                    upload_cfg = self.upload_cfg,
                    files=files
                )

            else:
                command = command_handler(self.session["mode"].capitalize())
                response = command.run(
                    user_input=user_input,
                    generator=generator,
                    session=self.session,
                    vector_db=self.vector_db,
                    cfg=self.cfg,
                    rag=self.rag,
                    embedding_model=self.embedding_model,
                    meter=self.meter,
                    text_db=self.text_db,
                    audit = self.audit,
                    upload_cfg = self.upload_cfg,
                    files=files
                )

            return response
        else:
            return jsonify({"error": "Token expired. Please re-authenticate."}), 401

    def get_regulator(self:"DZCompliEazeChatBot") -> dict:
        """Get database statistics and the used regulator."""
        try:
            if self.session is None:
                regulator = "RBI"
                regulator_list = ["rbi"]
                # regulators = "', '".join(regulator_list)
            elif "topics" not in self.session:
                self.session["topics"] = None
                regulator = "RBI"
                regulator_list = ["rbi"]
                # regulators = "', '".join(regulator_list)
            else:
                regulator_list = self.session["topics"]
                # regulator_list = helper.generate_regulator_list(session_dict=session_dict)
                if regulator_list is None or len(regulator_list) == 0 :
                    regulator = "RBI"
                    regulator_list = ["rbi"]
                    if self.cfg['DEPLOYMENT'] == 'SAAS':
                        username = self.session.get("email")
                        saas_workspace = f"{username}_workspace"
                        regulator = saas_workspace
                        regulator_list = [saas_workspace]                        
                    # regulators = "', '".join(regulator_list)
                else:
                    regulator_list.sort()
                    regulator_list = [ i.replace(" ","_").lower() for i in regulator_list]
                    regulator = ",".join(regulator_list)
                    # regulators = "', '".join(regulator_list)
            regulators = tuple(regulator_list)
            reg_query = """SELECT DISTINCT d.meta->>'regulator_document_type' AS regulator_document_type
            FROM docmeta d
            WHERE d.meta->>'doc_type' = 'document' and regulator IN :regulators;"""
            reg_params = {'regulators':regulators}
            results = self.text_db.execute_query(query=reg_query, params=reg_params)
            result_dict = {}
            list_of_doc_type=[]
            for i in results:
                list_of_doc_type.append(i["regulator_document_type"])

            for entry in list_of_doc_type:
                entry_query = """SELECT count(*) from docmeta d
                    WHERE d.meta->>'regulator_document_type' = :entry and regulator IN :regulators ;"""
                parameters = {'entry':entry,'regulators':regulators}
                temp_results = self.text_db.execute_query(query = entry_query, params=parameters)
                count = temp_results[0]
                result_dict[entry] = count

            latest_circular_query = """
                SELECT d.meta
                    FROM docmeta d
                    WHERE d.meta->>'table_circular_number' IS NOT NULL 
                    AND regulator IN :regulators
                    ORDER BY TO_DATE(d.meta->>'date', 'DD-MM-YYYY') DESC
                    LIMIT 1;
            """
            latest_params = {'regulators':regulators}
            latest_circular = self.text_db.execute_query(query = latest_circular_query, params=latest_params)

            # formatted_date = datetime.now(timezone("Asia/Kolkata")).date()
            # dates_list = [d["meta"]["date"] for d in latest_circular]
            # count_dates_list = ([datetime.strptime(i, "%d-%m-%Y").replace
            #     (tzinfo=timezone("Asia/Kolkata")).date() for i in dates_list])
            # diff_dates = [int((formatted_date - i).days) for i in count_dates_list]
            # index_date = np.argmin(diff_dates)
            if len(latest_circular) > 0:
                table_circular_number = latest_circular[0]["meta"].get("table_circular_number",'')
                date = latest_circular[0]["meta"].get("date",'')
                result_dict["Latest Circular"] = table_circular_number
                result_dict["Latest Circular Date"] = date
                result_upper_dict = {k.title(): v for k, v in result_dict.items()}
            else:
                result_dict["Latest Circular"] = ""
                result_dict["Latest Circular Date"] = ""
                result_upper_dict = {k.title(): v for k, v in result_dict.items()}

            if self.cfg['DEPLOYMENT'] == 'SAAS':
                return jsonify({"regulator": regulator, "metadata": result_upper_dict})
            else:
                return jsonify({"regulator": regulator.replace("_"," ").upper(), "metadata": result_upper_dict})
            
        except KeyError:
            return jsonify({"error"})


    def get_topic_response(self: "DZCompliEazeChatBot", user_input: str) -> str:
        """Return responses based on the specified topic.

        Args:
        ----
            user_input: User input specifying the topic.

        Returns:
        -------
            str: Response text based on the specified topic.

        """
        try:
            if user_input == "@Accounting Standards":
                self.session["topic"] = "Accounting Standards"
                tex = "Now you can ask your query about Accounting Standard \
                    guidelines prescribed by RBI"
            elif user_input == "@Asset Liability Management":
                self.session["topic"] = "Asset Liability Management"
                tex = "Now you can ask your query about Asset Liability \
                    Management guidelines prescribed by RBI"
            elif user_input == "@Financial statements":
                self.session["topic"] = "Financial statements"
                tex = "Now you can ask your query about Capital regulation \
                    guidelines prescribed by RBI"
            elif user_input == "@Credit card":
                self.session["topic"] = "Credit card"
                tex = "Now you can ask your query about Credit card \
                    guidelines prescribed by RBI"
            elif user_input == "@global":
                self.session["topic"] = "global"
                tex = "Now you can ask questions about any RBI guidelines"
            else:
                self.session["topic"] = "global"
                tex = "Sorry still working on that topic!"

        except KeyError as e:
            return f"An error occurred: {e}"
        return tex

    def get_pdf(self, id):
        try:
            # First check if this ID exists in docmeta
            check_file_query = f"SELECT meta FROM docmeta where id ='{id}';"
            resp = self.text_db.execute_query(check_file_query)
            mime_type = 'application/pdf'

            if resp and len(resp) > 0 and resp[0].get('meta', {}).get('upload_type', '').lower() in ['rcm', 'excel']:
                mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

            # Try to get from docdata first
            pdf_query = f"SELECT id, content FROM docdata where id = '{id}';"
            res = self.text_db.execute_query(pdf_query)
            
            pdf_content = None
            if res and len(res) > 0 and "content" in res[0]:
                pdf_content = res[0]["content"]
                logging.info(f"Found content in docdata for id: {id}")
            else:
                logging.info(f"Content not found in docdata for id: {id}, checking doccompare")
                
                # Try direct access to doccompare table
                # Check if the document exists first
                check_doc_query = f"SELECT document_id FROM doccompare WHERE document_id = '{id}';"
                doc_exists = self.text_db.execute_query(check_doc_query)
                
                if not doc_exists or len(doc_exists) == 0:
                    logging.warning(f"Document ID {id} not found in doccompare table")
                    return (
                        jsonify({"message": f"Document ID {id} not found in our database."}),
                        404,
                    )
                
                # Now fetch the binary content
                compare_query = f"SELECT binarycontent FROM doccompare WHERE document_id = '{id}';"
                logging.info(f"Executing query: {compare_query}")
                compare_res = self.text_db.execute_query(compare_query)
                
                if compare_res and len(compare_res) > 0:
                    if "binarycontent" in compare_res[0]:
                        pdf_content = compare_res[0]["binarycontent"]
                        logging.info(f"Found binary content for id: {id}")
                    else:
                        logging.warning(f"binarycontent field not found in result. Fields: {list(compare_res[0].keys())}")
                else:
                    logging.warning(f"No results returned from doccompare query for id: {id}")
            
            if not pdf_content:
                logging.warning(f"No PDF content found for id: {id}")
                return (
                    jsonify({"message": "Sorry, we do not have the requested PDF in our database."}),
                    404,
                )

            # Convert the content to bytes and return the PDF as a response
            try:
                pdf_bytes = bytes(pdf_content)
                logging.info(f"Successfully converted content to bytes for id: {id}")
                return Response(pdf_bytes, mimetype=mime_type)
            except Exception as byte_error:
                logging.error(f"Error converting content to bytes: {str(byte_error)}")
                return (
                    jsonify({"message": f"Error processing document: {str(byte_error)}"}),
                    500,
                )

        except Exception as e:
            logging.error(f"Error in get_pdf for id {id}: {str(e)}", exc_info=True)
            return (
                jsonify({"message": f"An error occurred: {str(e)}"}),
                500,
            )

    def topic_list(self) -> None:
        """Session regulator list from user input."""
        data = request.json
        self.session["topics"] = data["regulators"]
        regulator_list = self.session["topics"]
        if 'is_regulator_change' in data:
            self.session["mode"] = "question"
        if regulator_list is None or len(regulator_list) == 0:
            regulator_list = ["rbi"]
            self.session["topics"] = ["RBI"]
        else:
            regulator_list = [ i.replace(" ", "_").lower() for i in regulator_list]

        self.vector_db = vectordb_handler(self.cfg, self.embedding_model,regulator_list=regulator_list)

        self.rag = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db,
        )

        self.agent_worflow = workflow_handler(
            config=self.cfg,
            commands=self.commands,
            generator=self.generator,
            vector_db=self.vector_db,
            graph_db=self.graph_db,
            text_db=self.text_db,
            session=self.session,
            rag=self.rag,
            cfg=self.cfg,
            embedding_model=self.embedding_model,
            meter=self.meter,
            audit = self.audit
        )

        return jsonify(message="session variable set")
    
    def upload_file(
        self: "DZCompliEazeChatBot",
        document1: Union[str, bytes],
        document2: Union[str, bytes],
        doc1_name: str,
        doc2_name: str
    ) -> Tuple[str, str, str, str, str]:
        """
        Uploads two documents, processes them, and stores them in the database if they do not already exist.

        Args:
            document1 (Union[str, bytes]): The first document content, either as a file path or binary data.
            document2 (Union[str, bytes]): The second document content, either as a file path or binary data.
            doc1_name (str): The name of the first document.
            doc2_name (str): The name of the second document.

        Returns:
            Tuple[str, str, str, str, str]: 
                - A success message.
                - SHA256 hash of document 1.
                - SHA256 hash of document 2.
                - File path of document 1.
                - File path of document 2.

        Raises:
            ValueError: If document names are missing or document content is empty/invalid.
        """
        # Ensure both document names are provided
        if not doc1_name or not doc2_name:
            raise ValueError("Both document names are required")

        print(doc1_name, flush=True)

        doc_compare_folder_path = self.upload_cfg['LOCALSTORE']['DOCCOMPARE_FOLDER']

        document1_content = self.get_content(document1)
        document2_content = self.get_content(document2)

        if not document1_content or not document2_content:
            raise ValueError("Document content is empty or invalid.")

        # Generate SHA256 IDs
        doc1_id = self._calculate_fast_hash(document1_content)
        doc2_id = self._calculate_fast_hash(document2_content)
        existing_result = self.doc_compare_handler.get_result(doc1_id,doc2_id)
        if existing_result:
            print("Comparison result found in the database. Returning existing result.", flush=True)
            # If existing_result is a tuple that contains a Response, return just the Response.
            if isinstance(existing_result, tuple) and isinstance(existing_result[0], Response):
                return existing_result[0]
            elif isinstance(existing_result, Response):
                return existing_result
        # Ensure the compare folder exists
        self.connector.create_folder_if_not_exists(doc_compare_folder_path)
        # Get current time in IST
        current_time_ist = datetime.now(pytz.timezone('Asia/Kolkata'))
        username = self.session["user_name"]
        document1_path = None
        document2_path = None

        task_id = str(uuid.uuid4())
        logging.info(f"Created new comparison task with ID: {task_id}")
        with ThreadPoolExecutor(max_workers=1) as executor:
            future_doc1 = executor.submit(
                self._process_document,
                doc1_id, document1_content, doc1_name, doc_compare_folder_path, current_time_ist, username, task_id
            )
            print("Document 1 processing task has been submitted.",flush=True)
            future_doc2 = executor.submit(
                self._process_document,
                doc2_id, document2_content, doc2_name, doc_compare_folder_path, current_time_ist, username, task_id
            )
            print("Document 2 processing task has been submitted.",flush=True)
            document1_path, _ = future_doc1.result()
            document2_path, _ = future_doc2.result()
        
        print("Both documents processed successfully!",flush=True)
        return ("Documents uploaded successfully", doc1_id, doc2_id, document1_path, document2_path,task_id)
    
    
    def _convert_word_to_pdf(self, input_file: str, upload_folder) -> str:
        """
        Converts a Word document (DOC/DOCX) to a PDF using LibreOffice in headless mode.
        Returns the file path of the converted PDF.
        """
        output_folder = upload_folder
        command = [
            'libreoffice',
            '--headless',
            "--convert-to", "pdf",
            "--outdir", output_folder,
            input_file
        ]

        subprocess.run(command, check=False)
        base_name = os.path.splitext(os.path.basename(input_file))[0]
        pdf_file = os.path.join(output_folder, f"{base_name}.pdf")
        logging.info(f"Converted {input_file} to {pdf_file}")
        return pdf_file
    
    def _process_document(
        self: "DZCompliEazeChatBot",
        doc_id: str,
        content: Union[str, bytes],
        doc_name: str,
        folder_path: str,  # Not used for blob uploads but kept for compatibility.
        current_time: datetime,
        username: str,
        task_id: str
        ) -> Tuple[str, Optional[object]]:
        """
        Processes a single document by uploading it to Azure Blob Storage.
        If the document already exists (determined by its doc_id), its binary content is retrieved,
        uploaded, and the blob URL is returned. For new documents, the content is uploaded, text is extracted,
        and the document is inserted into the database.

        Returns:
            Tuple[str, Optional[object]]:
                - Blob URL where the document is stored.
                - Database entry for the document if newly added, otherwise None.
        """
        # Validate document ID
        if not self._is_valid_doc_id(doc_id):
            raise ValueError("Invalid document ID format")
        
        # Determine file extension based on content
        file_extension = self._get_file_extension(content)
        is_pdf = file_extension.lower() == '.pdf'
        is_word = file_extension.lower() in ['.doc', '.docx']

        if not is_pdf and not is_word:
            raise ValueError(f"Unsupported file type for {doc_name}: {file_extension}")

        # For new documents, if it's a Word file, convert it to PDF first.
        if is_word:
            upload_folder_path = self.cfg["DOCCOMPARE"]["UPLOAD_FOLDER"]

            # Write original Word content to a temporary file
            safe_blob_name = f"{self._sanitize_filename(doc_id)}{file_extension}"
            
            with open(folder_path+'/'+safe_blob_name, 'wb') as f:
                f.write(content)
            # Convert Word to PDF using LibreOffice
            pdf_file_path = self._convert_word_to_pdf(folder_path+'/'+safe_blob_name, upload_folder_path)
            with open(f"{pdf_file_path}",'rb') as f:
                content_bytes = f.read()

            # with open(temp_word_path, 'wb') as f:
            #     f.write(content_bytes)

            # Wait for a few seconds to ensure the file is accessible
            time.sleep(2)
            
            # Update variables to process the PDF version
            is_pdf = True
            file_extension = '.pdf'
            doc_name = os.path.splitext(doc_name)[0] + '.pdf'
            # Set the temporary file path to the PDF for text extraction later
            temp_file_path = pdf_file_path
        else:
            # Handle PDF: for strings, get content from file, for bytes use directly.
            if isinstance(content, bytes):
                content_bytes = content
            else:
                content_bytes = self.get_content(content)
            # Write PDF to a temporary file for text extraction
            safe_blob_name = f"{self._sanitize_filename(doc_id)}{file_extension}"
            temp_file_path = os.path.join("/tmp", safe_blob_name)
            with open(temp_file_path, 'wb') as f:
                f.write(content_bytes)

        # Update safe blob name in case file_extension was updated
        safe_blob_name = f"{self._sanitize_filename(doc_id)}{file_extension}"

        # Check if the document already exists in the database
        existing_binary = self.get_existing_binary(doc_id)
        if existing_binary:
            blob_url = "NA"
            logging.info(f"{doc_name} exists. Uploaded to {blob_url}")
            return blob_url, None
        else:
            # Upload the document to Azure Blob Storage and get its URL
            blob_url = "NA"
            logging.info(f"{doc_name} uploaded to blob storage at {blob_url}")
        
            # Process text content from the temporary file (PDF processing)
            if is_pdf:
                document_text = self.connector.get_pdf_text(temp_file_path)
            else:
                document_text = ""
            
            # Prepare data for database insertion
            doc_row = dict(
                document_id=doc_id,
                document_name=doc_name,
                binarycontent=content_bytes,
                uploaded_at=current_time,
                uploader_name=username,
                textcontent=document_text
            )
        
            doc_data = self.text_db.DocCompare(**doc_row)
            if doc_data:
                self.commit_session(doc_data)
        
            return blob_url, doc_data


    def _is_valid_doc_id(self, doc_id: str) -> bool:
        """Validate document ID format (assume xxHash output, 16 hex characters)."""
        return bool(re.match(r'^[a-fA-F0-9]{16}$', doc_id))

    def _sanitize_filename(self, filename: str) -> str:
        """Remove any potentially dangerous characters from the filename."""
        return re.sub(r'[^a-zA-Z0-9\-_]', '', filename)

    def _is_path_safe(self, file_path: str, base_dir: str) -> bool:
        file_path = os.path.abspath(file_path)
        base_dir = os.path.abspath(base_dir)
        return os.path.commonprefix([file_path, base_dir]) == base_dir

    def _secure_write_file(self, file_path: str, content: bytes) -> None:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'wb') as f:
            f.write(content)
        os.chmod(file_path, 0o640)

    def _secure_read_file(self, file_path: str) -> bytes:
        with open(file_path, 'rb') as f:
            return f.read()
    
    def _get_file_extension(self: "DZCompliEazeChatBot", content: Union[str, bytes]) -> str:
        """
        Determines the file extension based on the content.
        For bytes, simple magic number checks are used.
        """
        if isinstance(content, str):
            _, ext = os.path.splitext(content)
            return ext if ext else ''
        elif isinstance(content, bytes):
            if content.startswith(b'%PDF'):
                return '.pdf'
            elif content.startswith(b'PK'):
                return '.docx'
            elif content.startswith(b'D0CF11E0'):
                return '.doc'
            else:
                return ''
        return ''

    def get_content(self: "DZCompliEazeChatBot", doc: Union[str, bytes]) -> bytes:
        if isinstance(doc, bytes):
            return doc
        content = doc.read()
        if hasattr(doc, 'seek'):
            doc.seek(0)
        return content
    
    def get_existing_binary(self: "DZCompliEazeChatBot", doc_id: str) -> Optional[bytes]:
        query = """
            SELECT binarycontent
            FROM DocCompare
            WHERE document_id = :document_id
            LIMIT 1;
        """
        result = self.text_db.execute_query(query, {'document_id': doc_id})
        if result:
            return result[0]['binarycontent']
        return None

    def _calculate_fast_hash(self: "DZCompliEazeChatBot", content: Union[str, bytes]) -> str:
        if isinstance(content, str):
            content = content.encode("utf-8")
        elif not isinstance(content, bytes):
            content = str(content).encode("utf-8")
        return xxhash.xxh64(content).hexdigest()
    
    def commit_session(self: "DZCompliEazeChatBot", data) -> bool:
        with Session(self.text_db.engine) as session:
            session.add(data)
            try:
                session.commit()
                print("commit successful", flush=True)
                return True
            except Exception as e:
                session.rollback()
                logging.error(f"Error committing session: {e}", exc_info=True)
                return False

    def get_highlight_page_route(self):
        try:
            id = request.args.get("id")
            page_num = request.args.get("page_num", type=int)
            target_span = request.args.get("target_span")
            if not id or not page_num or not target_span:
                return jsonify({"error": "Missing required parameters"}), 400
            image = self.get_highlight_page(id, page_num, target_span)
            # img_io = io.BytesIO()
            # image.save(img_io, 'PNG')
            # img_io.seek(0)
            return jsonify(image)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    def highlight_bbox_on_page(self, id:str, page_num:int, bbox:list) -> Image.Image:
        data = self.text_db.execute_query(f"select content from docdata where id = '{id}'")
        if len(data) > 0:
            data = data[0].get("content", None)
        else:
            data = None
        if data:
            doc = fitz.open(stream=bytes(data), filetype="pdf")
        else:
            raise ValueError(f"No content found in database for id: {id}")
        assert page_num > 0 and page_num <= len(doc), f"Page number {page_num} is out of range for document with id {id}"
        page = doc[page_num-1]
        # bbox = [i/2 for i in bbox]
        # rect = fitz.Rect(*bbox)
        # highlight_color=(1, 1, 0, 0.3)
        # highlight = page.add_highlight_annot(rect)
        # highlight.set_colors(stroke=highlight_color[:3])
        # if len(highlight_color) > 3:
        #     highlight.set_opacity(highlight_color[3])
        # highlight.update()
        mat = fitz.Matrix(2, 2)  # 2x zoom for better quality
        pix = page.get_pixmap(matrix=mat)
        img_data = pix.tobytes("png")
        image = Image.open(io.BytesIO(img_data))
        # image.save("test_high.png", 'PNG', dpi=(400, 400))
        img_io = io.BytesIO()
        image.save(img_io, format='PNG')
        img_io.seek(0)
        img_bytes = img_io.read()
        img_base64 = base64.b64encode(img_bytes).decode('utf-8')
        return img_base64 

    def _find_direct_matches(self, bbox_list: List[Tuple[List[int], str]], target_span: str) -> Dict:
        matches = []
        for i, (bbox, text) in enumerate(bbox_list):
            text = re.sub(r'\s+', ' ', text.strip())
            similarity = fuzz.ratio(target_span, text)
            if similarity >= 10:
                matches.append({
                    'index': i,
                    'bbox': bbox,
                    'text': text,
                    'similarity': similarity
                })
        if matches:
            # Sort by similarity
            matches.sort(key=lambda x: x['similarity'], reverse=True)
            return matches[0]
        else:
            return {}

    def get_highlight_page(self, id:str, page_num:int, target_span:str) -> Image.Image:
        data = self.text_db.execute_query(f"select meta from docmeta where id = '{id}'")
        if len(data) > 0:
            data = data[0].get("meta", {})
        else:
            raise ValueError(f"No meta found in database for id: {id}")
        bboxes = data.get("bboxes", {})
        if str(page_num) not in bboxes:
            raise ValueError(f"No bboxes found for page {page_num} in document with id {id}")
        tups = bboxes[f"{page_num}"]
        match = self._find_direct_matches(tups, target_span)
        bbox = match['bbox']
        image = self.highlight_bbox_on_page(id, page_num, bbox)
        return {"image": image, "bbox": bbox, "matched_text": match['text']}