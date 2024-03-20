from flask import Flask, request, session, jsonify, send_file
from flask_session import Session
from werkzeug.middleware.proxy_fix import ProxyFix

#-------------------Flask import
from utils.authentication.auth_decorator import login_required
from utils.authentication.dz_authentication import DZAuthentication

from utils.chatbot import DZChatBot
#----non functional blocks imports
from utils.non_functional_block.user_management.user_management import DZUserManagement
from utils.non_functional_block.metering.llm_metering import DZLLMMeteringManager
from utils.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from utils.non_functional_block.Usage_limit_controller.usage_limit_controller import DZUsageLimitController

from dynaconf import Dynaconf


class DZComplieazeApp(Flask):
    """
    Class representing the Compileaze application.

    This class initializes the Flask application and various components required for the application such as chatbot, authentication, user management, metering, audit manager, and usage limit controller. It also registers routes for handling different API endpoints.

    Attributes:
        cfg: Dynaconf configuration settings.
        app: The Flask application object.
        chat_bot: Instance of DZChatBot for managing chat functionality.
        audit: Instance of DZLLMAuditManager for managing audit logs.
        user_management: Instance of DZUserManagement for managing user-related operations.
        authorize: Instance of DZAuthentication for handling user authentication.
        meter: Instance of DZLLMMeteringManager for managing metering operations.
        usage_limit_control: Instance of DZUsageLimitController for managing usage limit control.

    Methods:
        app_configuration: Configures the Flask application.
        allow_cors: Allows Cross-Origin Resource Sharing (CORS) for requests.
        register_routes: Registers routes for handling API endpoints.
        chat_display: Displays the chat interface.
        index: Displays the index page.
        update_session: Updates session variables.
        get_total_tokens_count_for_user: Retrieves the total token count for a user.
        get_tokens_count_for_user_in_timerange: Retrieves token count for a user within a specified time range.
        get_plans_list: Retrieves the list of available plans.
        get_user_current_plan: Retrieves the current plan of a user.
        get_user_plan_usage: Retrieves the usage of a user's plan.
        check_plan_limit_reached_for_user: Checks if a user has reached the limit of their plan.
    """

    def __init__(self, import_name, *args, **kwargs) -> None:
        """
        Initializes the DZComplieazeApp instance.

        Args:
            env_prefix: Prefix for environment variables.
            settings: Path to settings file.
            secret: Path to secret file.
        """
        
        self.cfg = Dynaconf(settings_files=["config/on_premise_config.toml","config/.secrets.toml"])
        super().__init__(import_name, *args, **kwargs)
        self.app_configuration()
        # Initialize routes
        self.add_url_rule("/", 'index',self.index)
        self.add_url_rule("/chat",'chat',self.chat_display)
        self.chat_bot = DZChatBot(config=self.cfg, session=session, app_instance=self)
        self.audit = DZLLMAuditManager(cfg=self.cfg)
        self.user_management = DZUserManagement(cfg=self.cfg)
        self.authorize = DZAuthentication(cfg=self.cfg, app=self, audit = self.audit, user_management=self.user_management, session=session)
        self.meter = DZLLMMeteringManager(cfg=self.cfg)
        self.usage_limit_control = DZUsageLimitController()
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
        self.add_url_rule("/chat",'chat',self.chat_display)
        self.add_url_rule("/get_response", 'get_response',self.chat_bot.get_response, methods=['GET', 'POST'])
        self.add_url_rule("/dz/assistant/metering/get_total_tokens_count_for_user", 'get_total_tokens_count_for_user',self.get_total_tokens_count_for_user, methods=['GET'])
        self.add_url_rule("/dz/assistant/metering/get_tokens_count_for_user_in_timerange", 'get_tokens_count_for_user_in_timerange',self.get_tokens_count_for_user_in_timerange, methods=['GET'])
        self.add_url_rule('/dz/assistant/usage_limit_controller/get_plans_list', 'get_plans_list',self.get_plans_list, methods=['GET'])
        self.add_url_rule('/dz/assistant/usage_limit_controller/get_user_current_plan', 'get_user_current_plan',self.get_user_current_plan, methods=['GET'])
        self.add_url_rule('/dz/assistant/usage_limit_controller/get_user_plan_usage', 'get_user_plan_usage',self.get_user_plan_usage, methods=['GET'])
        self.add_url_rule('/dz/assistant/usage_limit_controller/check_plan_limit_reached_for_user', 'check_plan_limit_reached_for_user',self.check_plan_limit_reached_for_user, methods=['GET'])
        self.add_url_rule('/update-session', 'update-session',self.update_session, methods=['POST'])




    @login_required
    def chat_display(self):
        """Displays the chat interface."""
        return send_file("/home/user/LLM/complieaze_6/bankereaze/frontend/build/index.html")
    

    def index(self):
        """Displays the index page."""
        return send_file("/home/user/LLM/complieaze_6/bankereaze/frontend/build/index.html")
    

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


# #-----------------metering api ---------------------
    
    def get_total_tokens_count_for_user(self):
        """
        Retrieves the total token count for a user.

        Returns:
            Response: JSON response containing the total token count.
        """
        username = session.get('profile', {}).get('email')
        result = self.meter.get_total_tokens_count_for_user(username)
        print("resultttt...",result)
        return jsonify(result)

    
    def get_tokens_count_for_user_in_timerange(self):
        """
        Retrieves token count for a user within a specified time range.

        Returns:
            Response: JSON response containing the token count within the specified time range.
        """
        username = session.get('profile', {}).get('email')
        timerange = request.args.get('time_range')
        result = self.meter.get_tokens_count_for_user_in_timerange(username,timerange)
        return jsonify(result)


    #-----usage limit controller api-------------------
    def get_plans_list(self):
        """
        Retrieves the list of available plans.

        Returns:
            Response: JSON response containing the list of available plans.
        """
        plans_list = self.usage_limit_control.get_plans_list()
        print(plans_list)
        return jsonify(plans_list)

    
    def get_user_current_plan(self):
        """
        Retrieves the current plan of a user.

        Returns:
            Response: JSON response containing the current plan of the user.
        """

        username = session.get('profile', {}).get('email')
        if not username:
            # Handle the case when user_id is not present in the session
            return jsonify({"error": "User ID not found in session"}), 400
        user_current_plan = self.usage_limit_control.get_user_current_plan(username)
        if not user_current_plan:
            # Handle the case when the user does not have a current plan
            return jsonify({"message": "User does not have a current plan"}), 404
        return jsonify(user_current_plan)

    
    def get_user_plan_usage(self):
        """
        Retrieves the usage of a user's plan.

        Returns:
            Response: JSON response containing the usage of the user's plan.
        """
        user_id = session.get('profile', {}).get('email')
        user_plan_usage = self.usage_limit_control.get_user_plan_usage(user_id)
        return jsonify(user_plan_usage)

    
    def check_plan_limit_reached_for_user(self):
        """
        Checks if a user has reached the limit of their plan.

        Returns:
            Response: JSON response indicating whether the plan limit is reached for the user.
        """
        user_id = session.get('profile', {}).get('email')
        plan_limit_reached = self.usage_limit_control.check_plan_limit_reached_for_user(user_id)
        return jsonify(plan_limit_reached)

