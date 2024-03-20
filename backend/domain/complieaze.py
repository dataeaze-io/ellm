import contextlib
import datetime
import logging
import os
import sys

import jwt

#-------------------Flask import
from backend.authentication.core.handler import authentication_handler
from backend.core.application import DZApplication

# import pdb
#--------------------Validation impoer
from backend.core.validator import validation
from backend.functional_blocks.chatbot import DZCompliEazeChatBot
from backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from backend.non_functional_block.metering.llm_metering import DZLLMMeteringManager
from backend.non_functional_block.usage_limit_controller.usage_limit_controller import (
    DZUsageLimitController,
)

#----non functional blocks imports
from backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, request, send_file, session
from flask_session import Session
from werkzeug.middleware.proxy_fix import ProxyFix

logging.basicConfig(level=logging.INFO)

class DzComplieaze(DZApplication):
    """Custom Flask application class for DZComplieaze."""

    def __init__(self, import_name, config_file, secret_config_file,
                static_folder="frontend/build",
                static_url_path="/",
                **kwargs) -> None:
        """Initialize the DZComplieazeApp.

        Args:
        ----
            import_name (str): The name of the import package.

        Returns:
        -------
            None

        """
        # self.check_app_config(config_file=config_file,
        #                       secret_config_file=secret_config_file)
        DZApplication.__init__(self,
                              import_name=import_name,
                              config_file=config_file,
                              secret_config_file=secret_config_file,
                              static_folder=static_folder,
                              static_url_path=static_url_path,
                              **kwargs)
        self.app = Flask(import_name, static_folder = static_folder, static_url_path=static_url_path)
        self.cfg = Dynaconf(settings_files=[config_file,secret_config_file])

        #check validation
        if not validation(config=self.cfg):
            logging.info("%s Configuration validation failed. Exiting...",self.cfg["PLATFORM"])
            sys.exit()

        self.import_name = import_name
        self.config_file = config_file
        self.secret_config_file = secret_config_file
        meter = DZLLMMeteringManager(cfg=self.cfg, app = self.app, session=session)
        self.audit = DZLLMAuditManager(cfg=self.cfg)
        self.user_management = DZUserManagement(cfg=self.cfg, app=self.app, session=session)
        self.authorize = authentication_handler(cfg=self.cfg, app=self.app, audit = self.audit, user_management=self.user_management, session=session)
        self.chat_bot = DZCompliEazeChatBot(config=self.cfg, session=session, app=self.app, meter=meter, auth_handler=self.authorize)
        self.usage_limit_control = DZUsageLimitController(session=session, app=self.app, cfg=self.cfg)
        self.app_configuration()

        self.register_routes()

    def app_configuration(self) -> None:
        """Configures the Flask application."""
        self.app.secret_key = self.cfg.COMPLIEAZE_SECRET_KEY
        self.app.config["DEBUG"] = True
        self.app.config["SESSION_PERMANENT"] = False
        self.app.config["SESSION_TYPE"] = "filesystem"
        self.app.config["SESSION_USE_SIGNER"] = True
        self.app.after_request(self.allow_cors)
        self.app.wsgi_app = ProxyFix(self.app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
        Session(self.app)

    def allow_cors(self, response):
        """Allows Cross-Origin Resource Sharing (CORS) for requests.

        Args:
        ----
            response: The HTTP response object.

        Returns:
        -------
            Response: The modified response object with CORS headers.

        """
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers[
            "Access-Control-Allow-Headers"
        ] = "Content-Type"
        return response


    def register_routes(self) -> None:
        """Registers routes for handling API endpoints."""
        # self.add_url_rule("/", 'index',self.index)
        self.app.route("/chat")(self.authorize.login_required(self.chat_display))
        # self.add_url_rule("/chat",'chat',self.chat_display)
        # self.add_url_rule('/update-session', 'update-session',self.update_session, methods=['POST'])
        self.app.route("/")(self.index)
        # self.app.route("/chat")(self.chat_display)
        self.app.route("/update-session", methods=["POST"])(self.update_session)
        self.app.route("/generate_token", methods = ["POST"])(self.generate_token)

    def chat_display(self):
        """Render the chat display.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered chat display.

        """
        return send_file("frontend/build/index.html")


    def index(self):
        """Render the index page.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered index page.

        """
        return send_file("frontend/build/index.html")


    def update_session(self):
        """Updates session variables.

        Returns
        -------
            Response: JSON response indicating the result of the operation.

        """
        data = request.json
        session["context_document"] = data.get("circularName")
        session["context_date"] = data.get("circularDate")
        return jsonify(message="Session variable set")

    def run_app(self):
        """Run the application.

        This method executes the main functionality of the application.

        Returns
        -------
            Output of the run method.

        """
        return self.app.run(host = "0.0.0.0", port=5002)

    def check_app_config(self,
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
            static_folder (str, optional): The path to the static folder. Defaults to "frontend/build".

        Raises:
        ------
            FileNotFoundError: If any of the required files or folders are not found.

        """
        if (
            os.path.exists(config_file)
            and os.path.exists(secret_config_file)
            and os.path.isfile(config_file)
            and os.path.isfile(secret_config_file   )
            and os.path.getsize(config_file) > 0
            and os.path.getsize(secret_config_file) > 0
            and os.path.exists(static_folder)
            and os.path.isdir(static_folder)
            and os.path.exists(os.path.join(static_folder, "index.html"))
        ):

            pass
        else:
            msg = "Config file not found."
            raise FileNotFoundError(msg)



    # def generate_token(self):
    #     # session = request.json  # Example session data
    #     with contextlib.suppress(Exception):
    #         email = session["profile"].get("email")

    #     payload = {
    #         "username": email,
    #         "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1),
    #     }
    #     secret_key = "dummy_key"
    #     # secret_key = self.app.config['SECRET_KEY']
    #     token = jwt.encode(payload, secret_key, algorithm="HS256")

    #     return jsonify({"token": token})
    
    def generate_token(self):
        # session = request.json  # Example session data
        with contextlib.suppress(Exception):
            try:
                email = session["profile"].get("email")
            except KeyError:
                return jsonify({"token": "Unable to generate token. Please try again."})           
            # email = session["profile"].get("email")

        payload = {
            "username": email,
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1),
        }
        secret_key = "dummy_key"
        # secret_key = self.app.config['SECRET_KEY']
        token = jwt.encode(payload, secret_key, algorithm="HS256")

        return jsonify({"token": token})
    def get_application(self):
        return self.app
