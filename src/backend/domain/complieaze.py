import contextlib
import datetime
import logging
import sys
import jwt
from pathlib import Path
import asyncio
from src.backend.authentication.core.handler import authentication_handler
from src.backend.core.application import DZApplication
from src.backend.core.validator import validation
from src.backend.functional_blocks.chatbot import DZCompliEazeChatBot
from src.backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from src.backend.non_functional_block.usage_limit_controller.usage_limit_controller import (
    DZUsageLimitController,
)
from src.backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)
from flask import send_from_directory, url_for, redirect,send_file
from dynaconf import Dynaconf
from flask import Flask, jsonify, request, session
from flask_session import Session 
from werkzeug.middleware.proxy_fix import ProxyFix
from src.backend.core.contactus import ContactUs
from src.backend.core.handler import (
    userdb_handler,
    relationaldb_handler
)
from src.backend.non_functional_block.rbac.access_required import api_access_required
from src.backend.temporal_workflows.api_service import LoginFlow
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.saas_fulfillment_apis.azure_saas_apis import DzAzureSaaSManager
from src.backend.saas_webhook.webhook_server import DzAzureWebhookHandler

class DzComplieaze(DZApplication):
    """Custom Flask application class for DZComplieaze."""

    def __init__(self: "DzComplieaze", import_name: str,
                 config_file: str,
                 secret_config_file : str,
                static_folder: str,
                static_url_path: str,
                **kwargs: dict) -> None:
        """Initialize the DZComplieazeApp.

        Args:
        ----
            import_name (str): The name of the import package.
            config_file (str): The path to the configuration file.
            secret_config_file (str): The path to the secret configuration file.
            static_folder (str): The path to the static foldere.
            static_url_path (str): The path to the static url.
            **kwargs (dict): Any other parameters.

        Returns:
        -------
            None

        """
        DZApplication.__init__(self,
                              import_name=import_name,
                              config_file=config_file,
                              secret_config_file=secret_config_file,
                              static_folder=static_folder,
                              static_url_path=static_url_path,
                              **kwargs)
        
        self.app = Flask(import_name,
                         static_folder = static_folder,
                         static_url_path=static_url_path)
        self.cfg = Dynaconf(settings_files=[config_file,secret_config_file])
        
        validation_status = validation(config=self.cfg)
        if not validation_status:
            
            logging.info("%s Configuration validation failed. Exiting...",
                         self.cfg["PLATFORM"])
            logging.info(f"validation:{validation_status}")
            self.register_validation()
            
            sys.exit()
            
        self.import_name = import_name
        self.config_file = config_file
        self.secret_config_file = secret_config_file
        self.user_db = userdb_handler(config=self.cfg)
        self.text_db = relationaldb_handler(config=self.cfg)
        
        self.audit = DZLLMAuditManager(user_db=self.user_db,cfg=self.cfg,session=session,app=self.app)
        
        self.user_management = DZUserManagement(cfg=self.cfg,
                                                 app=self.app,
                                                 session=session,
                                                 user_db=self.user_db,
                                                 text_db=self.text_db)
        self.authorize_google = authentication_handler(cfg=self.cfg,
                                                 app=self.app, audit = self.audit,
                                                 user_management=self.user_management,
                                                 session=session,
                                                 auth_provider = "GOOGLE")
        self.authorize_microsoft = authentication_handler(cfg=self.cfg,
                                                 app=self.app, audit = self.audit,
                                                 user_management=self.user_management,
                                                 session=session,
                                                 auth_provider = "MICROSOFT")
        self.chat_bot = DZCompliEazeChatBot(config=self.cfg,
                                            session=session,
                                            app=self.app,
                                            auth_handler = self.authorize_microsoft,
                                            audit=self.audit)
        self.usage_limit_control = (DZUsageLimitController
                                    (session=session,
                                     app=self.app,
                                     cfg=self.cfg,
                                     user_db=self.user_db))
        if self.cfg['DEPLOYMENT'] == 'SAAS':
            self.cfg['WORKSPACE'] = True
        self.workflow = LoginFlow(cfg=self.cfg, session=session, user_db=self.user_db)
        self.saas_manager = DzAzureSaaSManager(cfg= self.cfg,session=session, app=self.app, authorization =self.authorize_microsoft)
        self.webhook_handler = DzAzureWebhookHandler(cfg=self.cfg,
                                                     session=session,
                                                     app=self.app)

        self.app_configuration()

        self.register_routes()
        self.contactus = ContactUs(app=self)
        

    def app_configuration(self: "DzComplieaze") -> None:
        """Configure the Flask application."""
        self.app.secret_key = self.cfg.COMPLIEAZE_SECRET_KEY
        self.app.config["DEBUG"] = True
        self.app.config["SESSION_PERMANENT"] = False
        self.app.config["SESSION_TYPE"] = "filesystem"
        self.app.config["SESSION_USE_SIGNER"] = True
        self.app.after_request(self.allow_cors)
        self.app.wsgi_app = ProxyFix(self.app.wsgi_app,
                                     x_for=1, x_proto=1,
                                     x_host=1, x_prefix=1)
        Session(self.app)
    
    def allow_cors(self: "DzComplieaze", response: str) -> None:
        """Allow Cross-Origin Resource Sharing (CORS) for requests.

        Args:
        ----
            response: The HTTP response object.

        Returns:
        -------
            Response: The modified response object with CORS headers.

        """
        trusted_origin = None
        origin = None
        csp_policy = None
        try:
            trusted_origin = self.cfg["DOMAIN"]
            origin = request.headers.get("Origin")
            if origin == trusted_origin:
                response.headers["Access-Control-Allow-Origin"] = origin
            else:
                response.headers["Access-Control-Allow-Origin"] = "null"

            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
            csp_policy = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-eval';"
                "style-src 'self' 'unsafe-inline'; "
                "font-src 'self'; "
                "object-src 'none'; "
                "frame-ancestors 'none'; "
                "img-src 'self' data:; "
                "connect-src 'self'; "
            )
            response.headers["Content-Security-Policy-Report-Only"] = csp_policy

            # Clean up temporary objects before returning
            del trusted_origin, origin, csp_policy
            return response
        except Exception:
            # Clean up on exception
            if trusted_origin is not None:
                del trusted_origin
            if origin is not None:
                del origin
            if csp_policy is not None:
                del csp_policy
            raise
    
    def register_routes(self: "DzComplieaze") -> None:
        """Register routes for handling API endpoints."""
        # self.app.route("/chat")(self.chat_display)
        self.app.route("/chat")(self.authorize_microsoft.login_required(self.chat_display))
        self.app.route("/")(self.index)
        self.app.route("/access_denied")(self.error)
        self.app.route("/audit-dashboard")(api_access_required()(self.audit_dashboard))
        self.app.route("/admin")(self.authorize_microsoft.login_required(self.admin_page))
        self.app.route("/update-session", methods=["POST"])(self.update_session)
        self.app.route("/generate_token", methods = ["POST"])(self.generate_token)
        self.app.route("/logout_type", methods = ["POST"])(self.authentication_type)
        self.app.route("/serve_frontend")(self.authorize_microsoft.login_required(self.serve_frontend))
        if self.cfg['DEPLOYMENT'] == 'SAAS':
            self.app.route("/saas_validation", endpoint="saas_validation")(self.workflow_validation)

    def authentication_type(self: "DzComplieaze"):
        authentication_type = session.get("login_type", "")
        result = jsonify({"authentication_type": authentication_type})
        # Clean up after use
        del authentication_type
        return result

    def register_validation(self: "DzComplieaze") -> None:
        self.app.route("/validation", methods = ["GET","POST"])(self.validation)


    def validation(self: "DzComplieaze"):
        return jsonify(message= False)
    
    def serve_frontend(self: "DzComplieaze") -> None:
        """Render the index page.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered admin page.

        """
        return send_from_directory(self.app.static_folder, "index.html")

    def chat_display(self: "DzComplieaze") -> None:
        """Render the chat display.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered chat display.

        """
        return send_from_directory(self.app.static_folder, "index.html")


    def index(self: "DzComplieaze") -> None:
        """Render the index page.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered index page.

        """
        if self.cfg['WORKSPACE']:
            
            async def validate_and_render():
                valid = await self.workflow.validate_subscription()
                if valid:
                    logger.bind(phase="saas_manager").info("Subscription valid")
                    return send_file("frontend/build/index.html")
                else:
                    logger.bind(phase="saas_manager").info("Subscription not valid")
                    return redirect(url_for('saas_validation'))
            
            # Run the async function and return the result
            return asyncio.run(validate_and_render())
        else:
            # Original deployment logic
            return send_from_directory(self.app.static_folder, "index.html")


    def workflow_validation(self: "DzComplieaze") -> None:
        """Render the index page.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered index page.

        """
        return send_file("frontend/build/index.html")
    
    def error(self: "DzComplieaze") -> None:
        """Render the index page.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered index page.

        """
        return send_from_directory(self.app.static_folder, "index.html")


    def update_session(self: "DzComplieaze") -> None:
        """Update session variables.

        Returns
        -------
            Response: JSON response indicating the result of the operation.

        """
        data = None
        try:
            data = request.json
            session["context_document"] = data.get("circularName")
            session["context_date"] = data.get("circularDate")

            # Clean up temporary object before returning
            del data
            return jsonify(message="Session variable set")
        except Exception:
            # Clean up on exception
            if data is not None:
                del data
            raise
    def admin_page(self: "DzComplieaze") -> None:
        """Render the index page.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered admin page.

        """
        return send_from_directory(self.app.static_folder, "index.html")
    
    def audit_dashboard(self):
        """Render the audit page.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered audit page.

        """
        return send_from_directory(self.app.static_folder, "index.html")

    def run_app(self: "DzComplieaze") -> None:
        """Run the application.

        This method executes the main functionality of the application.

        Returns
        -------
            Output of the run method.

        """
        return self.app.run(host = "127.0.0.1", port=5000)

    def check_app_config(self: "DzComplieaze",
        config_file: str,
        secret_config_file: str,
        static_folder: str = "frontend/build",
    ) -> None:
        """Check if app config files are present.

        Args:
        ----
            app_name (str): The name of the application.
            config_file (str): The path to the configuration file.
            secret_config_file (str): The path to the secret configuration file.
            static_folder (str, optional): The path to the static folder"

        Raises:
        ------
            FileNotFoundError: If any of the required files or folders are not found.

        """
        if (
        Path(config_file).exists()
        and Path(secret_config_file).exists()
        and Path(config_file).is_file()
        and Path(secret_config_file).is_file()
        and Path(config_file).stat().st_size > 0
        and Path(secret_config_file).stat().st_size > 0
        and Path(static_folder).exists()
        and Path(static_folder).is_dir()
        and (Path(static_folder) / "index.html").exists()
    ):
            pass
        else:
            msg = "Config file not found."
            raise FileNotFoundError(msg)
    
    def generate_token(self):
        email = None
        payload = None
        secret_key = None
        token = None
        try:
            with contextlib.suppress(Exception):
                try:
                    email = session["profile"].get("email")
                except KeyError:
                    # Clean up before returning on error
                    del email, payload, secret_key, token
                    return jsonify({"token": "Unable to generate token. Please try again."})

            payload = {
                "username": email,
                "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1),
            }
            secret_key = "dummy_key"
            if session["login_type"] == "Microsoft":
                token = session['id_token']
            else:
                token = jwt.encode(payload, secret_key, algorithm="HS256")
            # Clean up temporary objects before returning
            del email, payload, secret_key
            return jsonify({"token": token})
        except Exception:
            # Clean up on exception
            if email is not None:
                del email
            if payload is not None:
                del payload
            if secret_key is not None:
                del secret_key
            if token is not None:
                del token
            raise
    def get_application(self):
        return self.app
