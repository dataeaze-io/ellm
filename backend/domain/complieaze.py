from flask import Flask, request, session, jsonify, send_file
from flask_session import Session
from werkzeug.middleware.proxy_fix import ProxyFix
from dynaconf import Dynaconf

#-------------------Flask import
from backend.authentication.core.handler import authentication_handler
from backend.functional_blocks.chatbot import DZChatBot
#----non functional blocks imports
from backend.non_functional_block.user_management.user_management import DZUserManagement
from backend.non_functional_block.metering.llm_metering import DZLLMMeteringManager
from backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from backend.non_functional_block.Usage_limit_controller.usage_limit_controller import DZUsageLimitController

class DzComplieaze(Flask):
    """Custom Flask application class for DZComplieaze."""


    def __init__(self, import_name, config_file, secret_config_file, *args, **kwargs) -> None:
        """
        Initialize the DZComplieazeApp.

        Args:
            import_name (str): The name of the import package.

        Returns:
            None
        """
        self.cfg = Dynaconf(settings_files=[config_file,secret_config_file])
        super().__init__(import_name, *args, **kwargs)
        self.app_configuration()
        self.meter = DZLLMMeteringManager(cfg=self.cfg, app=self, session=session)
        self.chat_bot = DZChatBot(config=self.cfg, session=session, app_instance=self, meter=self.meter)
        self.audit = DZLLMAuditManager(cfg=self.cfg)
        self.user_management = DZUserManagement(cfg=self.cfg, app=self, session=session)
        self.authorize = authentication_handler(cfg=self.cfg, app=self, audit = self.audit, user_management=self.user_management, session=session)
        self.usage_limit_control = DZUsageLimitController(session=session, app=self,cfg=self.cfg)
        self.register_routes()  

    def app_configuration(self):
        """
        Configures the Flask application.
        """
        self.secret_key = self.cfg.COMPLIEAZE_SECRET_KEY
        self.config['DEBUG'] = True
        self.config["SESSION_PERMANENT"] = False
        self.config["SESSION_TYPE"] = "filesystem"
        self.config["SESSION_USE_SIGNER"] = True 
        self.after_request(self.allow_cors)
        self.wsgi_app = ProxyFix(self.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
        Session(self) 


    def allow_cors(self, response):
        """
        Allows Cross-Origin Resource Sharing (CORS) for requests.

        Args:
            response: The HTTP response object.

        Returns:
            Response: The modified response object with CORS headers.
        """
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers[
            "Access-Control-Allow-Headers"
        ] = "Content-Type"  
        return response     


    def register_routes(self):
        """Registers routes for handling API endpoints."""
        self.add_url_rule("/", 'index',self.index)
        # self.add_url_rule("/chat",'chat',self.authorize.login_required(self.chat_display))
        self.add_url_rule("/chat",'chat',self.chat_display)
        self.add_url_rule('/update-session', 'update-session',self.update_session, methods=['POST'])


    def chat_display(self):
        """
        Render the chat display.

        Args:
            None

        Returns:
            flask.Response: The rendered chat display.
        """
        return send_file("frontend/build/index.html")
    

    def index(self):
        """
        Render the index page.

        Args:
            None

        Returns:
            flask.Response: The rendered index page.
        """
        return send_file("frontend/build/index.html")
    

    def update_session(self):
        """
        Updates session variables.

        Returns:
            Response: JSON response indicating the result of the operation.
        """
        data = request.json
        session['context_document'] = data.get('circularName')
        print(data.get('circularName'))
        return jsonify(message='Session variable set')

    def run_app(self):
        """
        Run the application.

        This method executes the main functionality of the application.

        Returns:
            Output of the run method.
        """
        return self.run()
