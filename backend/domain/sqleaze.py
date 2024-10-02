# import contextlib
# import datetime
# import logging
# import jwt
# from pathlib import Path
# from backend.authentication.core.handler import authentication_handler
# from backend.core.application import DZApplication
# # from backend.core.validator import validation
# from backend.functional_blocks.sqleaze_chatbot import DZSQLEazeChatBot
# from backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
# from backend.non_functional_block.metering.llm_metering import DZLLMMeteringManager
# from backend.non_functional_block.usage_limit_controller.usage_limit_controller import (
#     DZUsageLimitController,
# )
# from backend.non_functional_block.user_management.user_management import (
#     DZUserManagement,
# )
# from dynaconf import Dynaconf
# from flask import Flask, jsonify,  send_file, session
# from flask_session import Session
# from werkzeug.middleware.proxy_fix import ProxyFix
#
# logging.basicConfig(level=logging.INFO)
#
#
# class DZSQLEaze(DZApplication):
#     """Custom Flask application class for DZSQLEaze."""
#
#     def __init__(self: "DZSQLEaze", import_name: str,
#                  config_file: str,
#                  secret_config_file: str,
#                 static_folder: str,
#                 static_url_path: str,
#                 **kwargs: dict) -> None:
#         """Initialize the DZSQLEazeApp.
#
#         Args:
#         ----
#             import_name (str): The name of the import package.
#             config_file (str): The path to the configuration file.
#             secret_config_file (str): The path to the secret configuration file.
#             static_folder (str): The path to the static folder.
#             static_url_path (str): The path to the static url.
#             **kwargs (dict): Any other parameters.
#
#         Returns:
#         -------
#             None
#
#         """
#         DZApplication.__init__(self,
#                               import_name=import_name,
#                               config_file=config_file,
#                               secret_config_file=secret_config_file,
#                               static_folder=static_folder,
#                               static_url_path=static_url_path,
#                               **kwargs)
#
#         self.app = Flask(import_name,
#                          static_folder = static_folder,
#                          static_url_path=static_url_path)
#         try:
#             self.cfg = Dynaconf(settings_files=[config_file, secret_config_file])
#         except Exception as e:
#             logging.error("Error loading configuration: %s", e)
#             raise
#
#         # validation_status = validation(config=self.cfg)
#         # if not validation_status:
#
#         #     logging.info("%s Configuration validation failed. Exiting...",
#         #                  self.cfg["PLATFORM"])
#         #     logging.info(f"validation:{validation_status}")
#         #     self.register_validation()
#
#         #     sys.exit()
#
#         self.import_name = import_name
#         self.config_file = config_file
#         self.secret_config_file = secret_config_file
#         meter = DZLLMMeteringManager(cfg=self.cfg,
#                                      app = self.app,
#                                      session=session)
#
#         self.audit = DZLLMAuditManager(cfg=self.cfg)
#
#         self.user_management = DZUserManagement(cfg=self.cfg,
#                                                  app=self.app,
#                                                  session=session)
#
#         self.authorize = authentication_handler(cfg=self.cfg,
#                                                  app=self.app, audit = self.audit,
#                                                  user_management=self.user_management,
#                                                  session=session)
#
#         self.chat_bot = DZSQLEazeChatBot(config=self.cfg,
#                                             session=session,
#                                             app=self.app,
#                                             meter=meter,
#                                             auth_handler = self.authorize)
#                                             # auth_handler = self.authorize)
#
#         self.usage_limit_control = (DZUsageLimitController
#                                     (session=session,
#                                      app=self.app,
#                                      cfg=self.cfg))
#         self.app_configuration()
#
#         self.register_routes()
#
#     def app_configuration(self: "DZSQLEaze") -> None:
#         """Configure the Flask application."""
#         self.app.secret_key = self.cfg.COMPLIEAZE_SECRET_KEY
#         self.app.config["DEBUG"] = True
#         self.app.config["SESSION_PERMANENT"] = False
#         self.app.config["SESSION_TYPE"] = "filesystem"
#         self.app.config["SESSION_USE_SIGNER"] = True
#         self.app.after_request(self.allow_cors)
#         self.app.wsgi_app = ProxyFix(self.app.wsgi_app,
#                                      x_for=1, x_proto=1,
#                                      x_host=1, x_prefix=1)
#         Session(self.app)
#
#     def allow_cors(self: "DZSQLEaze", response: str) -> None:
#         """Allow Cross-Origin Resource Sharing (CORS) for requests.
#
#         Args:
#         ----
#             response: The HTTP response object.
#
#         Returns:
#         -------
#             Response: The modified response object with CORS headers.
#
#         """
#         response.headers["Access-Control-Allow-Origin"] = "*"
#         response.headers[
#             "Access-Control-Allow-Headers"
#         ] = "Content-Type"
#         return response
#
#
#     def register_routes(self: "DZSQLEaze") -> None:
#         """Register routes for handling API endpoints."""
#         self.app.route("/chat")(self.chat_display)
#         self.app.route("/")(self.index)
#         # self.app.route("/chat")(self.chat_display)
#         # self.app.route("/update-session", methods=["POST"])(self.update_session)
#         self.app.route("/generate_token", methods = ["POST"])(self.generate_token)
#
#     # def register_validation(self: "DZSQLEaze") -> None:
#     #     self.app.route("/validation", methods = ["GET","POST"])(self.validation)
#
#
#     def validation(self: "DZSQLEaze"):
#         return jsonify(message= False)
#
#     def chat_display(self: "DZSQLEaze") -> None:
#         """Render the chat display.
#
#         Args:
#         ----
#             None
#
#         Returns:
#         -------
#             flask.Response: The rendered chat display.
#
#         """
#         return send_file("frontend/build/index.html")
#
#
#     def index(self: "DZSQLEaze") -> None:
#         """Render the index page.
#
#         Args:
#         ----
#             None
#
#         Returns:
#         -------
#             flask.Response: The rendered index page.
#
#         """
#         return send_file("frontend/build/index.html")
#
#
#
#
#     def run_app(self: "DZSQLEaze") -> None:
#         print("we are in run app")
#         """Run the application.
#
#         This method executes the main functionality of the application.
#
#         Returns
#         -------
#             Output of the run method.
#
#         """
#         return self.app.run(host = "127.0.0.1", port=5000)
#
#     def check_app_config(self: "DZSQLEaze",
#         config_file: str,
#         secret_config_file: str,
#         static_folder: str = "frontend/build",
#     ) -> None:
#         """Check if app config files are present.
#
#         Args:
#         ----
#             app_name (str): The name of the application.
#             config_file (str): The path to the configuration file.
#             secret_config_file (str): The path to the secret configuration file.
#             static_folder (str, optional): The path to the static folder"
#
#         Raises:
#         ------
#             FileNotFoundError: If any of the required files or folders are not found.
#
#         """
#         if (
#         Path(config_file).exists()
#         and Path(secret_config_file).exists()
#         and Path(config_file).is_file()
#         and Path(secret_config_file).is_file()
#         and Path(config_file).stat().st_size > 0
#         and Path(secret_config_file).stat().st_size > 0
#         and Path(static_folder).exists()
#         and Path(static_folder).is_dir()
#         and (Path(static_folder) / "index.html").exists()
#     ):
#             pass
#         else:
#             msg = "Config file not found."
#             raise FileNotFoundError(msg)
#
#
#
#     # def generate_token(self):
#     #     # session = request.json  # Example session data
#     #     with contextlib.suppress(Exception):
#     #         email = session["profile"].get("email")
#
#     #     payload = {
#     #         "username": email,
#     #         "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1),
#     #     }
#     #     secret_key = "dummy_key"
#     #     # secret_key = self.app.config['SECRET_KEY']
#     #     token = jwt.encode(payload, secret_key, algorithm="HS256")
#
#     #     return jsonify({"token": token})
#
#     def generate_token(self):
#         # session = request.json  # Example session data
#         with contextlib.suppress(Exception):
#             try:
#                 email = session["profile"].get("email")
#             except KeyError:
#                 return jsonify({"token": "Unable to generate token. Please try again."})
#             # email = session["profile"].get("email")
#
#         payload = {
#             "username": email,
#             "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1),
#         }
#         secret_key = "dummy_key"
#         # secret_key = self.app.config['SECRET_KEY']
#         token = jwt.encode(payload, secret_key, algorithm="HS256")
#
#         return jsonify({"token": token})
#     def get_application(self):
#         print("we are in get ")
#         return self.app
#
#
#


# File: backend/domain/sqleaze.py

import contextlib
import datetime
import logging
import jwt
from pathlib import Path
from backend.authentication.core.handler import authentication_handler
from backend.core.application import DZApplication
# from backend.core.validator import validation
from backend.functional_blocks.sqleaze_chatbot import DZSQLEazeChatBot
from backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from backend.non_functional_block.metering.llm_metering import DZLLMMeteringManager
from backend.non_functional_block.usage_limit_controller.usage_limit_controller import (
    DZUsageLimitController,
)
from backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, send_file, session
from flask_session import Session
from werkzeug.middleware.proxy_fix import ProxyFix

logging.basicConfig(level=logging.INFO)


class DZSQLEaze(DZApplication):
    """Custom Flask application class for DZSQLEaze."""

    def __init__(self: "DZSQLEaze", import_name: str,
                 config_file: str,
                 secret_config_file: str,
                 static_folder: str,
                 static_url_path: str,
                 **kwargs: dict) -> None:
        """Initialize the DZSQLEazeApp.

        Args:
        ----
            import_name (str): The name of the import package.
            config_file (str): The path to the configuration file.
            secret_config_file (str): The path to the secret configuration file.
            static_folder (str): The path to the static folder.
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
                         static_folder=static_folder,
                         static_url_path=static_url_path)
        try:
            self.cfg = Dynaconf(settings_files=[config_file, secret_config_file])
        except Exception as e:
            logging.error("Error loading configuration: %s", e)
            raise

        self.import_name = import_name
        self.config_file = config_file
        self.secret_config_file = secret_config_file
        meter = DZLLMMeteringManager(cfg=self.cfg,
                                     app=self.app,
                                     session=session)

        self.audit = DZLLMAuditManager(cfg=self.cfg)

        self.user_management = DZUserManagement(cfg=self.cfg,
                                                 app=self.app,
                                                 session=session)

        self.authorize_google = authentication_handler(cfg=self.cfg,
                                                 app=self.app, audit=self.audit,
                                                 user_management=self.user_management,
                                                 session=session,
                                                 auth_provider="GOOGLE")
        self.authorize_microsoft = authentication_handler(cfg=self.cfg,
                                                 app=self.app, audit=self.audit,
                                                 user_management=self.user_management,
                                                 session=session,
                                                 auth_provider="MICROSOFT")

        self.chat_bot = DZSQLEazeChatBot(config=self.cfg,
                                            session=session,
                                            app=self.app,
                                            meter=meter,
                                            auth_handler=self.authorize_microsoft)

        self.usage_limit_control = (DZUsageLimitController
                                    (session=session,
                                     app=self.app,
                                     cfg=self.cfg))
        self.app_configuration()

        self.register_routes()

    def app_configuration(self: "DZSQLEaze") -> None:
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

    def allow_cors(self: "DZSQLEaze", response: str) -> None:
        """Allow Cross-Origin Resource Sharing (CORS) for requests.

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


    def register_routes(self: "DZSQLEaze") -> None:
        """Register routes for handling API endpoints."""
        self.app.route("/chat")(self.chat_display)
        self.app.route("/")(self.index)
        self.app.route("/generate_token", methods=["POST"])(self.generate_token)

    def validation(self: "DZSQLEaze"):
        return jsonify(message=False)

    def chat_display(self: "DZSQLEaze") -> None:
        """Render the chat display.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered chat display.

        """
        return send_file("frontend/build/index.html")


    def index(self: "DZSQLEaze") -> None:
        """Render the index page.

        Args:
        ----
            None

        Returns:
        -------
            flask.Response: The rendered index page.

        """
        return send_file("frontend/build/index.html")

    def run_app(self: "DZSQLEaze") -> None:
        """Run the application.

        This method executes the main functionality of the application.

        Returns
        -------
            Output of the run method.

        """
        return self.app.run(host="127.0.0.1", port=5000)

    def check_app_config(self: "DZSQLEaze",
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
        with contextlib.suppress(Exception):
            try:
                email = session["profile"].get("email")
            except KeyError:
                return jsonify({"token": "Unable to generate token. Please try again."})

        payload = {
            "username": email,
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1),
        }
        secret_key = "dummy_key"
        token = jwt.encode(payload, secret_key, algorithm="HS256")

        return jsonify({"token": token})
    def get_application(self):
        return self.app
