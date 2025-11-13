"""Module for Chat Bot functionality."""

import importlib
from datetime import datetime
from typing import Mapping
from dynaconf import Dynaconf
from flask import Flask, Response, jsonify, request, session,has_request_context
from flask_swagger_ui import get_swaggerui_blueprint
import io
import re
import json
import toml
import uuid
import pytz
from io import BytesIO
from typing import Union
import logging
import base64
import fitz
from rapidfuzz import fuzz
from PIL import Image
from typing import Tuple,List, Dict
from concurrent.futures import ThreadPoolExecutor
from src.backend.core.chatbot import DzChatBot
from src.backend.core.handler import (
    command_handler,
    embedding_handler,
    generator_handler,
    graphdb_handler,
    relationaldb_handler,
    vectordb_handler,
    workflow_handler,
    userdb_handler,
    get_billing_decorator
)
from src.backend.functional_blocks.rag_handler import DZRAGHandler
from src.backend.non_functional_block.chat_history.llm_chat_history import DZChatHistory
# from src.backend.license_manager.license_manager import LicenseManager
from src.backend.non_functional_block.data_pipeline.document.document_statedb_manager import DocumentStatedbManager
from src.backend.non_functional_block.data_pipeline.regulator.regulator_node_creator import RegulatorNodeCreator
from src.backend.non_functional_block.data_pipeline.regulator.regulator_edge_creator import RegulatorEdgeCreator
from src.backend.non_functional_block.data_pipeline.core.handler import (
    data_loader_handler, prompt_processor_handler,
    node_resolver_handler,
    prompt_factory_handler,
    get_connector_handler,
    get_file_processor_handler
)
from src.backend.non_functional_block.browse.browse_wrapper import (
    DZDocumentBrowse,
)

from src.backend.non_functional_block.rbac.rbac_wrapper import RbacManagerWrapper
from src.backend.non_functional_block.doc_comparator.doc_compare_wrapper import CompareDocWrapper
from src.backend.non_functional_block.doc_comparator.doc_compare_handler import CompareDocHandler
from src.backend.non_functional_block.user_management.user_management_handler import DZUserManagementHandler
from src.backend.utils.checklist_download_excel import ChecklistExcelGenerator
from src.backend.non_functional_block.document_uploader.document_uploader import DocumentUploaderWrapper
from src.backend.non_functional_block.document_uploader.get_pdf import GetPdf
from src.backend.non_functional_block.doc_comparator.process_document import ProcessDocument
from src.backend.license_manager.license_manager import LicenseManagerFactory
from src.backend.core.dataingestion import DataIngestion
from src.backend.non_functional_block.regulator_dashboard.regulator_completeness import DZRegulatorCompleteness
from src.backend.core.subscription_handler import SubscriptionHandlerFactory
from src.backend.functional_blocks.rate_limiter import RateLimiterFactory
from src.backend.non_functional_block.doc_comparator.process_document import MockFileStorage
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.functional_blocks.get_progress import GetIngestionProgress

logger = logger.bind(phase="application")

class DZCompliEazeChatBot(DzChatBot):
    """Class representing the chatbot functionality."""

    def __init__(
        self: "DZCompliEazeChatBot",
        config: Dynaconf,
        session: session,
        app: Flask,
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
        self.audit = audit
        self.auth_handler = auth_handler
        self._subscription_handler = None
        self._init_core_components()
        self._init_data_pipeline_components()
        self._init_handlers()
        self.register_routes()
        self.register_commands(
            auth_handler=self.auth_handler,
            generator=self.generator,
            graph_db=self.graph_db,
            vector_db=self.vector_db,
            session=self.session,
            rag=self.rag,
            cfg=self.cfg,
            app=self.app,
            text_db=self.text_db,
            license_manager=self.license_manager,
            audit=self.audit,
        )
    
        self.register_command_routes()
        self._init_additional_components()
        
    def _refresh_components(self, regulator_list) -> None:
        """Refresh components with updated regulator list."""
        # Get subscription handler safely - will return None during initialization
        subscription_handler = self._get_subscription_handler()
        self.generator = generator_handler(config=self.cfg, subscription_handler=subscription_handler)
        
        if not self.cfg["DISABLE_VECTOR_DB"]:
            self.vector_db = vectordb_handler(
                self.cfg, self.embedding_model, regulator_list=regulator_list
            )
            
            self.rag = DZRAGHandler(
                cfg=self.cfg,
                vector_db=self.vector_db,
                generator=self.generator,
                text_db=self.text_db,
                graph_db=self.graph_db,
                session = self.session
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
                audit=self.audit,
            )

    def _get_username_safely(self) -> str:
        """Get username from session safely, handling cases when there's no request context."""
        try:
            if has_request_context() and self.session:
                username =  self.session.get("email", "")
                return username
            else:
                # No request context, return empty string or default
                return ""
        except Exception as e:
            logger.warning(f"Could not get username from session: {e}")
            return ""
        
    def _get_subscription_handler(self):
        """Get subscription handler, creating it safely."""
        if self._subscription_handler is None:
            try:
                # Create with current session, even if empty
                current_session = {}
                if has_request_context() and self.session:
                    current_session = self.session
                
                self._subscription_handler = SubscriptionHandlerFactory.create_handler(
                    config=self.cfg,
                    text_db=self.text_db,
                    session=current_session
                )
            except Exception as e:
                logger.error(f"Failed to create subscription handler: {e}")
                self._subscription_handler = None
                
        return self._subscription_handler
    
    def _init_core_components(self) -> None:
        """Initialize core components."""
        # self.license_manage = LicenseManager(config=self.cfg, session=self.session)
        
        if not self.cfg["DISABLE_VECTOR_DB"]:
            self.embedding_model = embedding_handler(config=self.cfg)
            self.embedding_model = embedding_handler(config=self.cfg)
            self.vector_db = vectordb_handler( config=self.cfg, embedding=self.embedding_model)
            
        else:
            self.vector_db = None
            self.embedding_model = None

        if not self.cfg["DISABLE_GRAPH_DB"]:
            self.graph_db = graphdb_handler(config=self.cfg)
        else:
            self.graph_db = None

        self.text_db = relationaldb_handler(config=self.cfg)
        subscription_handler = self._get_subscription_handler()
        self.generator = generator_handler(config=self.cfg, subscription_handler=subscription_handler)
        self.user_db = userdb_handler(config=self.cfg)
        self.rag = DZRAGHandler(
            cfg=self.cfg,
            vector_db=self.vector_db,
            generator=self.generator,
            text_db=self.text_db,
            graph_db=self.graph_db,
            session = self.session
        )
        self.billing_spike = get_billing_decorator(config=self.cfg)
        self.license_manager = LicenseManagerFactory.get_license_manager(cfg=self.cfg, session=self.session, auth_handler=self.auth_handler, text_db=self.text_db)
        self.data_ingestion = DataIngestion(text_db=self.text_db)
    
    def _init_data_pipeline_components(self) -> None:
        """Initialize data pipeline components."""
        subscription_handler = self._get_subscription_handler()
        self.connector = get_connector_handler(
            config=self.upload_cfg, 
            subscription_handler=subscription_handler
        )
        self.processor = get_file_processor_handler(
            file_type="pdf",
            chunk_size=self.upload_cfg["CHUNK_SIZE"],
            chunk_overlap=self.upload_cfg["CHUNK_OVERLAP"],
            connector=self.connector,
        )
        self.statedb_manager = DocumentStatedbManager(
            text_db=self.text_db,
            processor=self.processor,
            config_data_ingestion=self.upload_cfg,
            connector=self.connector,
        )
        self.node_creator = RegulatorNodeCreator(textdb=self.text_db)
        self.edge_creator = RegulatorEdgeCreator(graph_db=self.graph_db)
        self.node_resolver = node_resolver_handler(config=self.upload_cfg, text_db=self.text_db)
        self.prompt_factory = prompt_factory_handler(config=self.upload_cfg)
        self.regulator_completeness = DZRegulatorCompleteness(session=self.session,app=self.app,cfg=self.cfg)
        self.prompt_processor = prompt_processor_handler(
            config=self.upload_cfg,
            general_config=self.cfg,
            generator=self.generator,
            prompts=self.prompt_factory.get_prompts(cfg = self.cfg),
            connector=self.connector,
            statedb_manager=self.statedb_manager,
            text_db=self.text_db
        )
        # Use LocalRateLimiter instead of Ray actor for better memory efficiency
        # If you need distributed rate limiting across multiple processes, set use_ray=True
        self.rate_limiter = RateLimiterFactory.create_rate_limiter(
            rpm=self.cfg['RATE_LIMITER']['RATE_LIMITS'],
            use_ray=False  # Set to True only if you need distributed rate limiting
        )
        self.data_loader = data_loader_handler(
            config=self.upload_cfg,
            statedb_manager=self.statedb_manager,
            embedding_model=self.embedding_model,
            data_ingestion_config=self.upload_cfg,
            app_platform_config=self.cfg,
            node_creator=self.node_creator,
            edge_creator=self.edge_creator,
            node_resolver=self.node_resolver,
            prompt_processor=self.prompt_processor,
            connector=self.connector,
            vector_db=self.vector_db,
            rate_limiter=self.rate_limiter
        )

    def _init_handlers(self) -> None:
        """Initialize workflow handlers."""
        self.agent_worflow = workflow_handler(
            config=self.cfg,
            commands=getattr(self, "commands", {}),
            generator=self.generator,
            vector_db=self.vector_db,
            graph_db=self.graph_db,
            text_db=self.text_db,
            session=self.session,
            rag=self.rag,
            cfg=self.cfg,
            embedding_model=self.embedding_model,
            audit=self.audit,
        )
        
    def _init_additional_components(self) -> None:
        """Initialize additional components."""
        self.rbac_manager = RbacManagerWrapper(
            app=self.app, session=self.session, cfg=self.cfg, user_db=self.user_db,text_db=self.text_db
        )
        self.browse = DZDocumentBrowse(
            cfg=self.cfg, app=self.app, session=self.session, audit=self.audit
        )
        self.user_management_handler = DZUserManagementHandler(
            cfg=self.cfg, session=self.session, user_db=self.user_db,text_db=self.text_db
        )
        self.chat_history = DZChatHistory(
            cfg=self.cfg,
            user_db=self.user_db,
            app=self.app,
            session=self.session,
            circular_obj=self.commands.get("circular"),
        )
        self.doc_compare_wrapper = CompareDocWrapper(
            session=self.session,
            app=self.app,
            cfg=self.cfg,
            text_db=self.text_db,
            comparedoc_obj=self.commands.get("comparedoc"),
            user_db=self.user_db,
        )
        self.doc_compare_handler = CompareDocHandler(
            text_db=self.text_db,
            comparedoc_obj=self.commands.get("comparedoc"),
            cfg=self.cfg,
            user_db=self.user_db,
            session=self.session,
        )
        self.check_excel_generator = ChecklistExcelGenerator(app=self.app)
        self.document_uploader = DocumentUploaderWrapper(
            app=self.app,
            statedb_manager=self.statedb_manager,
            text_db=self.text_db,
            command=self.commands,
            session=self.session,
            connector=self.connector,
            upload_cfg=self.upload_cfg,
            data_loader=self.data_loader,
            cfg = self.cfg,
            audit = self.audit,
            prompt_processor = self.prompt_processor,
            license_manager=self.license_manager
        )
        self.get_pdf = GetPdf(text_db=self.text_db, app=self.app, auth_handler=self.auth_handler)
        self.process_doc = ProcessDocument(text_db = self.text_db,cfg = self.cfg,connector=self.connector)
        self.ingestion_progress = GetIngestionProgress(cfg=self.cfg,text_db=self.text_db,app=self.app,graph_db=self.graph_db)
        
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
            "checklist": command_handler("checklist",**kwargs),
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
            "sonarq": command_handler(
                "sonarq", rule="/sonarq", methods=["GET", "POST"], **kwargs,
            ),
            "search": command_handler("search"),
            "circularqa": command_handler("circularqa",**kwargs),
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
            "sonarq":[]
        }

        for command, routes in self.command_routes.items():
            if len(routes) > 0:
                for route_name in routes:
                    full_import_path = f"src.backend.command.{command}"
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
        # Set up Swagger UI
        self._setup_swagger_ui()
        
    def _setup_swagger_ui(self) -> None:
        """Set up Swagger UI for API documentation."""
        self.SWAGGER_URL = "/swagger"
        self.API_URL = f'{self.cfg["DOMAIN"]}swagger.json'
        self.swaggerui_blueprint = get_swaggerui_blueprint(
            self.SWAGGER_URL, self.API_URL, config={"app_name": "complieaze"}
        )
        self.app.register_blueprint(self.swaggerui_blueprint, url_prefix=self.SWAGGER_URL)
        
    def apply_decorators(self, view_func):
        decorated = self.auth_handler.login_required(view_func)
        if self.cfg.get("ENABLE_LICENSE_VALIDATION"):
            decorated = self.license_manager.license_validator(decorated)
        return decorated


    def register_routes(self: "DZCompliEazeChatBot") -> None:
        """Register routes for the Flask application.

        Args:
        ----
            None

        Returns:
        -------
            None

        """
        self.app.route("/get_response", methods=["GET", "POST"])(self.apply_decorators(self.get_response))
        self.app.route("/get_topic", methods=["POST"])(self.topic_list)
        self.app.route("/get_regulator")(self.get_regulator)
        self.app.route("/swagger.json", methods=["GET"])(self.swagger)
        self.app.route("/get_docs", methods = ["GET"])(self.get_docs)
        self.app.route("/data_ingestion", methods=["POST"])(self.data_ingestion_api)
        if self.cfg['DEPLOYMENT'] == 'MARKETPLACE':
            self.app.route("/models_info", methods=["POST"])(self.models_info_api)
        self.app.route("/highlight_span", methods=["POST","GET"])(self.get_highlight_page_route)
        self.app.route("/get_domain",methods=["POST","GET"])(self.get_perplexity_domain)
        if self.cfg['DEPLOYMENT'] == 'SAAS':
            self.app.route("/session_validation", methods=["GET"])(self.session_validation)
        self.app.route("/get_questions",methods=["GET"])(self.get_questions)

            
    def get_questions(self):
        regulator_list = None
        placeholders = None
        query = None
        params = None
        result = None
        try:
            if self.session.get("topics") and len(self.session["topics"]) > 0:
                regulator_list = [i.replace(" ", "_").lower() for i in sorted(self.session["topics"])]
            else:
                regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]
            placeholders = ",".join([f":reg{i}" for i in range(len(regulator_list))])
            query = f"""SELECT question, regulator FROM questions WHERE regulator IN ({placeholders});"""
            params = {f"reg{i}": reg for i, reg in enumerate(regulator_list)}
            result = self.text_db.execute_query(query, params)
            # Clean up temporary objects before returning
            del regulator_list, placeholders, query, params
            return jsonify(result)
        except Exception:
            # Clean up on exception
            if regulator_list is not None:
                del regulator_list
            if placeholders is not None:
                del placeholders
            if query is not None:
                del query
            if params is not None:
                del params
            if result is not None:
                del result
            raise

    def get_perplexity_domain(self):
        domains = None
        query = None
        results = None
        d = None
        
        try:
            # Query to get website domains (URLs) from organizations table
            domains = []
            query = "SELECT domain FROM organizations ORDER BY domain"
            results = self.text_db.execute_query(query=query)
            if results:
                for i in results:
                    d = i['domain']
                    domains.append(d)
            # Clean up temporary objects before returning
            del query, results, d
            return jsonify({"domain": domains}), 200
            
        except KeyError:
            # Clean up on exception
            if domains is not None:
                del domains
            if query is not None:
                del query
            if results is not None:
                del results
            if d is not None:
                del d
            return jsonify({"error": "Unable to retrieve domain information at this time. Please try again later."}), 500
        except Exception:
            # Clean up on exception
            if domains is not None:
                del domains
            if query is not None:
                del query
            if results is not None:
                del results
            if d is not None:
                del d
            return jsonify({"error": "Unable to retrieve domain information at this time. Please try again later."}), 500        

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
        
    def get_docs(self):
        try:
            # Build regulator list
            if self.session.get("topics") and len(self.session["topics"]) > 0:
                regulator_list = [
                    i.replace(" ", "_").lower() 
                    for i in sorted(self.session["topics"])
                ]
            else:
                regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]

            # Query directly extracting fields from meta
            query = """
            select 
                meta->>'circular_number' as circular_number,
                meta->>'norm_number' as norm_number,
                meta->>'subject' as subject,
                meta->>'table_circular_number' as table_circular_number,
                regulator
            from docmeta
            where meta ->> 'doc_type' = 'document' 
            and regulator = ANY(:regulators)
            """

            params = {"regulators": regulator_list}

            # Execute query
            results = self.text_db.execute_query(query=query, params=params)

            results_for_completion = []

            for row in results:
                r = row._mapping if hasattr(row, "_mapping") else row

                results_for_completion.append({
                    "circular_number": r["circular_number"],
                    "norm_number": r["norm_number"],
                    "subject": r["subject"],
                    "table_circular_number": r["table_circular_number"],
                    "regulator": r["regulator"]
                })

            return jsonify(results_for_completion), 200
        except Exception as e:
            logger.error(f"Error in get_docs: {e}")
            return jsonify({"error": "Unable to retrieve documents at this time. Please try again later."}), 500

    def swagger(self):
        with open(self.cfg["SWAGGER_FILE"], 'r') as f:
            return jsonify(json.load(f)) 
    
    def _init_session_variables(self) -> None:
        """Initialize session variables if they don't exist."""
        if "history" not in self.session:
            self.session["history"] = []
        if "mode" not in self.session:
            self.session["mode"] = "question"
        if "topic" not in self.session:
            self.session["topic"] = "global"
        if "topics" not in self.session:
            self.session["topics"] = None
            
    def _setup_regulators_and_components(self) -> None:
        """Setup regulator list and refresh components if needed."""
        # Get regulator list
        regulator_list = self._get_regulator_list()
        
        # Set user LOB if username is available
        username = self.session.get("email")
        if username:
            lob_str = self.user_management_handler.get_user_lob(username)
            self.session["user_lob"] = lob_str if lob_str else ""
            
        # Refresh vector DB and RAG components with updated regulator list
        self._refresh_components(regulator_list)
        return self.generator
        
    def _get_regulator_list(self):
        """Get the list of regulators from the session."""
        if self.cfg['WORKSPACE']:
            username = session.get("email")
            saas_workspace = f'{username.lower()}_workspace'
            regulator_list = [saas_workspace]

        if self.session is None or "topics" not in self.session:
            return [self.cfg["PUBLIC_REGULATORS"][0].lower()]
            
        regulator_list = self.session["topics"]
        if not regulator_list:
            return [self.cfg["PUBLIC_REGULATORS"][0].lower()]
            
        return [i.lower() for i in regulator_list]
    
    def _get_user_input_from_request(self) -> str:
        """Extract user input from the request."""
        if request.is_json:
            data = request.get_json()
            user_input = data.get("user_input")
        else:
            user_input = request.form.get("user_input")
            
        if not user_input:
            raise ValueError("user_input not found in request data.")
            
        return user_input
    
    def _check_valid_commands(self, user_input):
        valid_commands = set(cmd.lower() for cmd in self.cfg["COMMANDS"]["VALID_COMMANDS"])
        
        # Mapping for display names in response
        command_display_names = {
            "action": "checklist",
            "compliance": "browse",
            "circular": "summary"
        }
        
        command = user_input[0].lower()
        if command not in valid_commands:
            # Build commands list with renamed display names
            commands_list_str = ", ".join(
                f"/{command_display_names.get(cmd, cmd)}" 
                for cmd in sorted(valid_commands)
            )
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": (
                            f"The '{command}' command is invalid. "
                            f"Please enter a valid command from the provided list: [ {commands_list_str} ]."
                        ),
                    },
                },
            )
        
    def get_response(self: "DZCompliEazeChatBot") -> jsonify:
        """Handle user input and returns appropriate responses.

        Returns
        -------
            Response: JSON response containing the chatbot's response.

        """
        token = self.session["id_token"]
        if not token:
            logging.warning("No id_token found in session")
            return jsonify({"error": "Authentication token missing. Please log in."}), 401

        token_expired = self.auth_handler.is_token_expired(token)
        logging.info(f"Token expired check: {token_expired}")

        if token_expired:
            logging.warning("Token expired for session id_token")
            return jsonify({"error": "Token expired. Please re-authenticate."}), 401
        
        # Initialize session variables if not present
        self._init_session_variables()
        generator = self._setup_regulators_and_components()

        response = None
        files = None
        try:
            user_input = self._get_user_input_from_request()
            if not user_input:
                return jsonify({"error": "No user input provided."}), 400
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
            invalid_response = self._check_valid_commands(user_input)
            if invalid_response:
                return invalid_response
            if user_input[0].lower() == "comparedoc":                
                # Check for file uploads
                if 'file1' in request.files and 'file2' in request.files:
                    document1 = request.files['file1']
                    document2 = request.files['file2']
                    doc1_name = document1.filename
                    doc2_name = document2.filename
                    
                    # Get MIME types
                    doc1_mimetype = document1.content_type
                    doc2_mimetype = document2.content_type
                    
                    logger.info(f"Document 1 MIME type: {doc1_mimetype}")  # e.g., application/pdf
                    logger.info(f"Document 2 MIME type: {doc2_mimetype}") 
                    import os
                     # Get file extensions
                    doc1_extension = os.path.splitext(doc1_name)[1].lower()
                    doc2_extension = os.path.splitext(doc2_name)[1].lower()
                    
                    logger.info(f"Document 1 format: {doc1_extension}")  # e.g., .pdf, .docx, .txt
                    logger.info(f"Document 2 format: {doc2_extension}")
                    result = self.upload_file(document1, document2, doc1_name, doc2_name)
                    if isinstance(result, tuple):  # or check tuple length
                        upload_status, doc1_id, doc2_id, document1_path, document2_path, task_id = result
                    else:
                        return result, 200
                    logger.info(f"Upload Status: {upload_status}")
                    logger.info(f"Document 1 ID: {doc1_id}")
                    logger.info(f"Document 2 ID: {doc2_id}")
                    logger.info(f"Document 1 Path: {document1_path}")
                    logger.info(f"Document 2 Path: {document2_path}")
                    
                    files = f"Document 1 Path: {document1_path}, Document 2 Path: {document2_path}, doc1_id:{doc1_id},doc2_id:{doc2_id},doc1_name:{doc1_name},doc2_name:{doc2_name}, task_id:{task_id}"
                elif 'file1' in request.form and 'file2' in request.form:
                    # Handle file IDs - retrieve document info from database
                    doc1_id = request.form.get('file1')
                    doc2_id = request.form.get('file2')
                    
                    logger.info(f"Debug - Raw form data: file1={doc1_id}, file2={doc2_id}")
                    
                    try:
                        # Query database to get binary content
                        query = "SELECT id, content FROM docdata WHERE id IN (:doc1_id, :doc2_id)"
                        results = self.text_db.execute_query(query, {"doc1_id": doc1_id, "doc2_id": doc2_id})
                        
                        if len(results) != 2:
                            return {"error": f"Could not find both documents. Found {len(results)} out of 2."}, 400
                        
                        # Create a mapping of id to content
                        doc_data = {row['id']: row['content'] for row in results}
                        
                        # Check if both documents exist
                        if doc1_id not in doc_data or doc2_id not in doc_data:
                            return {"error": "One or both document IDs not found in database"}, 404
                        
                        # Query docmeta table to get subjects for both documents
                        meta_query = "SELECT id, meta->>'subject' as subject FROM docmeta WHERE id IN (:doc1_id, :doc2_id)"
                        meta_results = self.text_db.execute_query(meta_query, {"doc1_id": doc1_id, "doc2_id": doc2_id})
                        
                        if len(meta_results) != 2:
                            return {"error": f"Could not find metadata for both documents. Found {len(meta_results)} out of 2."}, 400
                        
                        # Create a mapping of id to subject
                        doc_subjects = {row['id']: row['subject'] for row in meta_results}
                        
                        # Get subjects for both documents
                        doc1_subject = doc_subjects.get(doc1_id, f"document_{doc1_id}")
                        doc2_subject = doc_subjects.get(doc2_id, f"document_{doc2_id}")
                        
                        logger.info(f"Document 1 Subject: {doc1_subject}")
                        logger.info(f"Document 2 Subject: {doc2_subject}")
                        
                        # Get binary content and convert memoryview to bytes - FIXED
                        doc1_content = doc_data[doc1_id]
                        doc2_content = doc_data[doc2_id]
                        
                        # Convert memoryview to bytes if necessary
                        if isinstance(doc1_content, memoryview):
                            doc1_binary = bytes(doc1_content)
                        else:
                            doc1_binary = doc1_content
                            
                        if isinstance(doc2_content, memoryview):
                            doc2_binary = bytes(doc2_content)
                        else:
                            doc2_binary = doc2_content
                        
                        logger.info(f"Retrieved doc1 binary size: {len(doc1_binary)} bytes")
                        logger.info(f"Retrieved doc2 binary size: {len(doc2_binary)} bytes")
                        logger.info(f"Doc1 content type: {type(doc1_binary)}")
                        logger.info(f"Doc2 content type: {type(doc2_binary)}")
                        
                        # Detect formats
                        doc1_result = self.detect_supported_file_format(doc1_binary)
                        doc2_result = self.detect_supported_file_format(doc2_binary)
                        
                        if doc1_result[0] is None:
                            return {"error": "Document 1 is not a supported format (PDF or Word only)"}, 400
                        
                        if doc2_result[0] is None:
                            return {"error": "Document 2 is not a supported format (PDF or Word only)"}, 400
                        
                        doc1_extension, doc1_mimetype = doc1_result
                        doc2_extension, doc2_mimetype = doc2_result
                        
                        # Create filenames using subjects
                        sanitized_doc1_subject = self.process_doc.sanitize_filename(doc1_subject)
                        sanitized_doc2_subject = self.process_doc.sanitize_filename(doc2_subject)
                        
                        doc1_name = f"{sanitized_doc1_subject}{doc1_extension}"
                        doc2_name = f"{sanitized_doc2_subject}{doc2_extension}"
                        
                        logger.info(f"Document 1 filename: {doc1_name}")
                        logger.info(f"Document 2 filename: {doc2_name}")
                        
                        # Create BytesIO objects from binary data
                        doc1_stream = BytesIO(doc1_binary)
                        doc2_stream = BytesIO(doc2_binary)
                        
                        # Create mock file objects
                        document1 = MockFileStorage(doc1_stream, doc1_name, doc1_mimetype)
                        document2 = MockFileStorage(doc2_stream, doc2_name, doc2_mimetype)
                        
                        # logger.info information (same format as file upload)
                        logger.info(f"Document 1 MIME type: {doc1_mimetype}")
                        logger.info(f"Document 2 MIME type: {doc2_mimetype}")
                        logger.info(f"Document 1 format: {doc1_extension}")
                        logger.info(f"Document 2 format: {doc2_extension}")
                        
                        # Validate supported formats before processing
                        supported_extensions = {'.pdf', '.docx', '.doc'}
                        if doc1_extension not in supported_extensions or doc2_extension not in supported_extensions:
                            return {"error": "Only PDF and Word documents (.pdf, .docx, .doc) are supported"}, 400
                        
                        # Process the same way as uploaded files
                        result = self.upload_file(document1, document2, doc1_name, doc2_name)
                        if isinstance(result, tuple):
                            upload_status, new_doc1_id, new_doc2_id, document1_path, document2_path, task_id = result
                        else:
                            return result, 200
                            
                        logger.info(f"Upload Status: {upload_status}")
                        logger.info(f"Document 1 ID: {new_doc1_id}")
                        logger.info(f"Document 2 ID: {new_doc2_id}")
                        logger.info(f"Document 1 Path: {document1_path}")
                        logger.info(f"Document 2 Path: {document2_path}")
                        
                        files = f"Document 1 Path: {document1_path}, Document 2 Path: {document2_path}, doc1_id:{new_doc1_id},doc2_id:{new_doc2_id},doc1_name:{doc1_name},doc2_name:{doc2_name}, task_id:{task_id}"
                        
                    except Exception as e:
                        logger.info(f"Error retrieving documents from database: {str(e)}")
                        import traceback
                        traceback.print_exc()
                        return {"error": f"Failed to retrieve documents: {str(e)}"}, 500
                else:
                    return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content": {
                                "asstresponse": (
                                    "Please provide two documents for comparison using the file upload feature."
                                ),
                            },
                        },
                    )

            command = self.commands.get(user_input[0].lower())
            response = command.run(
                user_input=user_input,
                generator=generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                graph_db=self.graph_db,
                text_db=self.text_db,
                # rag_isg=self.rag_isg,
                embedding_model=self.embedding_model,
                audit =self.audit,
                upload_cfg = self.upload_cfg,
                files = files
            )

        elif self.session["mode"] == "circularqa":
            # command = command_handler(self.session["mode"].capitalize())
            command = self.commands.get("circularqa")
            response = command.run(
                user_input=user_input,
                generator=generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                embedding_model=self.embedding_model,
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
                text_db=self.text_db,
                audit = self.audit,
                upload_cfg = self.upload_cfg,
                files=files
            )

        return response

    def get_regulator(self: "DZCompliEazeChatBot") -> dict:
        """Get database statistics and the used regulator."""
        try:
            # Determine regulators with simplified logic
            if not hasattr(self, 'session') or self.session is None or 'topics' not in self.session or not self.session["topics"]:
                regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]
                regulator_display = self.cfg["PUBLIC_REGULATORS"][0]
            else:
                regulator_list = [i.replace(" ", "_").lower() for i in sorted(self.session["topics"])]
                regulator_display = ",".join(regulator_list).replace("_", " ").upper()

            if self.cfg['WORKSPACE']:
                username = self.session.get("email")
                regulator_display = f"{username}_workspace"
                regulator_list = [f"{username.lower()}_workspace"]
                self.session["topics"] = [f"{username.lower()}_workspace"]
            regulators = tuple(regulator_list)
            
            # Get document types and counts in a single query
            doc_type_query = """
                SELECT 
                    d.meta->>'regulator_document_type' AS regulator_document_type,
                    COUNT(*) AS count
                FROM docmeta d
                WHERE d.meta->>'doc_type' = 'document' 
                AND regulator IN :regulators
                GROUP BY d.meta->>'regulator_document_type'
            """
            doc_type_results = self.text_db.execute_query(query=doc_type_query, params={'regulators': regulators})

            result_dict = {
                item["regulator_document_type"]: item["count"]
                for item in doc_type_results if item["regulator_document_type"]
            }

            # --- 2️⃣ Get latest circular using PostgreSQL date function ---
            latest_circular_query = """
                SELECT 
                    COALESCE(
                        NULLIF(d.meta->>'table_circular_number', 'NA'),
                        NULLIF(d.meta->>'circular_number', 'NA'),
                        d.meta->>'subject',
                        d.meta->>'title',
                        d.meta->>'norm_number',
                        'NA'
                    ) AS circular_name,
                    TO_CHAR(
                        COALESCE(get_document_date(d.meta, d.created_at), d.created_at),
                        'DD-MM-YYYY'
                    ) AS date
                FROM docmeta d
                WHERE regulator IN :regulators
                AND d.meta->>'doc_type' = 'document'  
                AND (
                    (d.meta->>'table_circular_number' IS NOT NULL AND d.meta->>'table_circular_number' != 'NA')
                    OR (d.meta->>'circular_number' IS NOT NULL AND d.meta->>'circular_number' != 'NA')
                    OR (d.meta->>'subject' IS NOT NULL)
                    OR (d.meta->>'title' IS NOT NULL)
                    OR (d.meta->>'norm_number' IS NOT NULL)
                )
                ORDER BY 
                    COALESCE(get_document_date(d.meta, d.created_at), d.created_at) DESC
                LIMIT 1;
            """


            try:
                latest_circular = self.text_db.execute_query(
                    query=latest_circular_query,
                    params={'regulators': regulators}
                )
            except Exception as e:
                logger.warning(f"⚠️ get_document_date query failed, falling back to created_at only: {e}")
                # Fallback to created_at if the function call fails
                fallback_query = """
                    SELECT 
                        COALESCE(
                            NULLIF(d.meta->>'table_circular_number', 'NA'),
                            NULLIF(d.meta->>'circular_number', 'NA'),
                            d.meta->>'subject',
                            d.meta->>'title',
                            d.meta->>'norm_number',
                            'NA'
                        ) AS circular_name,
                        TO_CHAR(d.created_at, 'DD-MM-YYYY') AS date
                    FROM docmeta d
                    WHERE regulator IN :regulators
                    AND d.meta->>'doc_type' = 'document'
                    AND (
                        (d.meta->>'table_circular_number' IS NOT NULL AND d.meta->>'table_circular_number' != 'NA')
                        OR (d.meta->>'circular_number' IS NOT NULL AND d.meta->>'circular_number' != 'NA')
                        OR d.meta->>'subject' IS NOT NULL
                        OR d.meta->>'title' IS NOT NULL
                    )
                    ORDER BY d.created_at DESC
                    LIMIT 1;
                """
                latest_circular = self.text_db.execute_query(
                    query=fallback_query,
                    params={'regulators': regulators}
                )

            # --- 3️⃣ Prepare final result ---
            if latest_circular:
                circular_name = latest_circular[0].get("circular_name", "")
                # Replace 'NA' with empty string if that's what we got
                if circular_name == 'NA':
                    circular_name = ""
                result_dict["Latest Circular"] = circular_name
                result_dict["Latest Circular Date"] = latest_circular[0].get("date", "")
            else:
                result_dict["Latest Circular"] = ""
                result_dict["Latest Circular Date"] = ""

            # --- 4️⃣ Format keys ---
            result_upper_dict = {k.title(): v for k, v in result_dict.items()}

            return jsonify({"regulator": regulator_display, "metadata": result_upper_dict})

        except KeyError as e:
            logger.error(f"KeyError in get_regulator: {e}", exc_info=True)
            return jsonify({"error": "Unable to retrieve regulator information. Please try again later."}), 500
        except Exception as e:
            logger.error(f"Unexpected error in get_regulator: {e}", exc_info=True)
            return jsonify({"error": "Unable to retrieve regulator information. Please try again later."}), 500
                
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

    def topic_list(self) -> None:
        """Session regulator list from user input."""
        data = request.json
        self.session["topics"] = data["regulators"]
        regulator_list = self.session["topics"]
        if 'is_regulator_change' in data:
            self.session["mode"] = "question"
        if regulator_list is None or len(regulator_list) == 0:
            regulator_list = [self.cfg["PUBLIC_REGULATORS"][0].lower()]
            self.session["topics"] = [self.cfg["PUBLIC_REGULATORS"][0]]
        else:
            regulator_list = [ i.replace(" ", "_").lower() for i in regulator_list]

        if self.cfg['WORKSPACE']:
            username = session.get("email")
            saas_workspace = f'{username.lower()}_workspace'
            regulator_list = [saas_workspace]

        if not self.cfg["DISABLE_VECTOR_DB"]:
            self.vector_db = vectordb_handler(self.cfg, self.embedding_model,regulator_list=regulator_list)

            self.rag = DZRAGHandler(
                cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db,session = self.session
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
        doc_compare_folder_path = None
        document1_content = None
        document2_content = None
        doc1_id = None
        doc2_id = None
        existing_result = None
        current_time_ist = None
        username = None
        document1_path = None
        document2_path = None
        task_id = None
        future_doc1 = None
        future_doc2 = None

        # Ensure both document names are provided
        if not doc1_name or not doc2_name:
            raise ValueError("Both document names are required")

        logger.info(f"Debug - upload_file called with doc1_name: {doc1_name}, doc2_name: {doc2_name}")

        doc_compare_folder_path = self.upload_cfg['LOCALSTORE']['DOCCOMPARE_FOLDER']

       
        # Content needs to be extracted from file objects
        logger.info("Extracting content from file objects")
        document1_content = self.process_doc.get_content(document1)
        document2_content = self.process_doc.get_content(document2)

        if not document1_content or not document2_content:
            raise ValueError("Document content is empty or invalid.")

        # Generate SHA256 IDs if not provided
        doc1_id = self.process_doc.calculate_fast_hash(document1_content)
        doc2_id = self.process_doc.calculate_fast_hash(document2_content)
        
        existing_result = self.doc_compare_handler.get_result(doc1_id, doc2_id)
        if existing_result:
            logger.info("Comparison result found in the database. Returning existing result.")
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
            # Pass is_database_content parameter to process_document
            future_doc1 = executor.submit(
                self.process_doc.process_document,
                doc1_id, 
                document1_content, 
                doc1_name, 
                doc_compare_folder_path, 
                current_time_ist, 
                username, 
                task_id,
            )
            logger.info("Document 1 processing task has been submitted.")
            
            future_doc2 = executor.submit(
                self.process_doc.process_document,
                doc2_id, 
                document2_content, 
                doc2_name, 
                doc_compare_folder_path, 
                current_time_ist, 
                username, 
                task_id,
            )
            logger.info("Document 2 processing task has been submitted.")
            
            document1_path, _ = future_doc1.result()
            document2_path, _ = future_doc2.result()
        
        logger.info("Both documents processed successfully!")
        result = ("Documents uploaded successfully", doc1_id, doc2_id, document1_path, document2_path, task_id)
        # Clean up large binary content and temporary objects
        del document1_content, document2_content, doc_compare_folder_path, existing_result
        del current_time_ist, username, future_doc1, future_doc2
        return result

    def get_username(self):
        return self.session.get("email")
    
    
    def data_ingestion_api(self):
        """
        API endpoint to trigger the data ingestion script.
        If already ingested, returns a message without running the script again.
        If not ingested, updates the flag first, then starts ingestion.
        """
        try:
            # Step 1: Check ingestion status
            logger.info("Step 1: Checking ingestion status...")
            status_result = self.data_ingestion.check_ingestion_status()
            logger.info(f"Step 1: Status check result - {status_result}")

            if status_result["status"] == "already_ingested":
                logger.info("Data is already ingested, returning status.")
                # Return message that data is already ingested
                return jsonify(status_result)

            # Step 2: Mark ingestion as started BEFORE triggering script
            logger.info("Step 2: Updating ingestion flag...")
            update_result = self.text_db.update_ingestion_flag()
            logger.info(f"Step 2: Ingestion flag update result - {update_result}")

            if update_result.get("status") != "updated":
                logger.info("Failed to update ingestion flag.")
                # If updating the flag fails, return an error response
                return jsonify({"status": "failed", "message": "Failed to update ingestion flag before starting script."})

            # Step 3: Run the ingestion script
            logger.info("Step 3: Executing ingestion script...")
            script_path = self.cfg["DATABASE_UPDATE_SCRIPT"]
            response = self.data_ingestion.execute_script(script_path)
            logger.info(f"Step 3: Script execution result - {response}")

            # Return the script execution response
            return jsonify(response)

        except Exception as e:
            # Log and return a generic error message if something goes wrong
            logger.info(f"An error occurred: {str(e)}")
            logging.error(f"API Error: {e}")
            return jsonify({"status": "failed", "message": "An error occurred during data ingestion."}), 500
    
    def models_info_api(self):
        """s
        API endpoint to fetch model configuration information for various use cases.
        Returns:
            JSON response with model names or error message on failure.
        """
        try:
            data = {
                "question_answering": self.cfg["QUESTION_ANSWERING"]["MODEL_NAME"],
                "changes_references": self.cfg["REFERENCES_CHANGES"]["MODEL_NAME"],
                "checklist_creation": self.cfg["CHECKLIST_CREATION"]["MODEL_NAME"],
                "compare_doc": self.cfg["COMPARE_DOCUMENT"]["MODEL_NAME"]
            }
            return jsonify({"status": "success", "models": data}), 200
        except Exception as e:
            logging.error(f"[models_info_api] Error occurred: {e}", exc_info=True)
            return jsonify({"status": "failed", "message": "Unable to fetch model information", "error": str(e)}), 500

    
    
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
        data = None
        doc = None
        page = None
        mat = None
        pix = None
        img_data = None
        image = None
        img_io = None
        img_bytes = None
        img_base64 = None
        try:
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

            mat = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            image = Image.open(io.BytesIO(img_data))
            img_io = io.BytesIO()
            image.save(img_io, format='PNG')
            img_io.seek(0)
            img_bytes = img_io.read()
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')
            # Clean up large binary objects and image data before returning
            del data, doc, page, mat, pix, img_data, image, img_io, img_bytes
            return img_base64
        except Exception:
            # Clean up on exception
            if data is not None:
                del data
            if doc is not None:
                del doc
            if page is not None:
                del page
            if mat is not None:
                del mat
            if pix is not None:
                del pix
            if img_data is not None:
                del img_data
            if image is not None:
                del image
            if img_io is not None:
                del img_io
            if img_bytes is not None:
                del img_bytes
            raise 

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
        data = None
        bboxes = None
        tups = None
        match = None
        bbox = None
        image = None
        try:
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
            # Clean up temporary objects before returning
            del data, bboxes, tups, match, bbox
            return {"image": image, "bbox": bbox, "matched_text": match['text']}
        except Exception:
            # Clean up on exception
            if data is not None:
                del data
            if bboxes is not None:
                del bboxes
            if tups is not None:
                del tups
            if match is not None:
                del match
            if bbox is not None:
                del bbox
            raise
    
    # Detect file format from binary content (PDF and Word only)
    def detect_supported_file_format(self,binary_content):
        """Detect file format from binary content - PDF and Word only"""
        # Ensure we have bytes object
        if isinstance(binary_content, memoryview):
            binary_content = bytes(binary_content)
        
        if binary_content.startswith(b'%PDF'):
            return '.pdf', 'application/pdf'
        elif binary_content.startswith(b'PK'):  # ZIP-based formats (docx, etc.)
            if b'word/' in binary_content[:1000]:
                return '.docx', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            else:
                # Unsupported ZIP format
                return None, None
        else:
            # Check for older DOC format (less reliable)
            if binary_content.startswith(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'):  # OLE2 signature
                # Could be DOC, but we need to verify
                if b'Microsoft Office Word' in binary_content[:2048] or b'Word.Document' in binary_content[:2048]:
                    return '.doc', 'application/msword'
            
            # Unsupported format
            return None, None