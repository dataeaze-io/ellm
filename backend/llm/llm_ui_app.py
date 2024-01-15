import app.config.config as cfg

from app.core.vector_db_handler import VectorDBHandler
from app.functional_blocks.prompt_manager import PromptManager
from app.functional_blocks.conversation_handler import ConversationHandler
from app.core.vector_creator import VectorCreator
from app.authentication.google_auth import GoogleAuth
# from app.non_functional_block.chat_history.llm_core_chat_history_manager_wrapper import llm_core_chat_history_manager_wrapper
from app.compliance_functional_blocks.compliance_wrapper import ComplianceWrapper
from app.non_functional_block.chat_history.llm_core_chat_history_manager_wrapper import ChatHistoryWrapper
from app.non_functional_block.user_management.user_management_wrapper import UserManagementWrapper
from datetime import datetime

# vc = VectorCreator()
# db = VectorDBHandler(vc.emb_model)


#----non functional blocks imports
from app.non_functional_block.chat_history.llm_core_chat_history_manager_wrapper import ChatHistoryWrapper
from app.non_functional_block.user_management.user_management_wrapper import UserManagementWrapper
from datetime import datetime
from app.non_functional_block.metering.llm_metering_manager_wrapper import LLMMeteringManagerWrapper
from app.non_functional_block.audit.llm_audit_manager_wrapper import LLMAuditManagerWrapper
from app.non_functional_block.Usage_limit_controller.usage_limit_controller_wrapper import UsageLimitControllerWrapper

#-------------non functional blocks------------------------
chat_history = ChatHistoryWrapper()
user_management = UserManagementWrapper()
metering = LLMMeteringManagerWrapper()
audit = LLMAuditManagerWrapper()
usage_limit_controller = UsageLimitControllerWrapper()



#----non functional blocks imports
from app.non_functional_block.chat_history.llm_core_chat_history_manager_wrapper import ChatHistoryWrapper
from app.non_functional_block.user_management.user_management_wrapper import UserManagementWrapper
from datetime import datetime
from app.non_functional_block.metering.llm_metering_manager_wrapper import LLMMeteringManagerWrapper
from app.non_functional_block.audit.llm_audit_manager_wrapper import LLMAuditManagerWrapper
from app.non_functional_block.Usage_limit_controller.usage_limit_controller_wrapper import UsageLimitControllerWrapper

#-------------non functional blocks------------------------
chat_history = ChatHistoryWrapper()
user_management = UserManagementWrapper()
metering = LLMMeteringManagerWrapper()
audit = LLMAuditManagerWrapper()
usage_limit_controller = UsageLimitControllerWrapper()


pr = ComplianceWrapper()
from flask import Flask, redirect, url_for, session, jsonify, request
import requests

from flask_session import Session

from werkzeug.middleware.proxy_fix import ProxyFix
from authlib.integrations.flask_client import OAuth
from app.authentication.auth_decorator import login_required


app = Flask(
    __name__,
    static_folder="/home/user/LLM/genAI/bankereaze/frontend/build",
    static_url_path="/",
)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)
app.secret_key = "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k8B"
oauth = OAuth(app)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

def allow_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers[
        "Access-Control-Allow-Headers"
    ] = "Content-Type"  # Add Content-Type header
    return response

app.after_request(allow_cors)

oauth = GoogleAuth.authorization(app)
chat = ConversationHandler()
user_management = UserManagementWrapper()
chat = ChatHistoryWrapper()


# ---------------frontend api--------------
@app.route("/chat")
@login_required
def chat_display():

    return app.send_static_file("index.html")

@app.route("/")
def index():

    return app.send_static_file("index.html")

#---------------backend api----------------------------

@app.route("/get_response", methods=["GET", "POST"])
def get_response():
    user_input = request.json["user_input"]
    response = pr.prompt_manager_wrapper(user_input)
    return response



@app.route("/authorize")
def authorize():
    try:
        google = oauth.create_client("google")  # create the google oauth client
        token = (
            google.authorize_access_token()
        )  # Access token from google (needed to get user info)
        resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
        user_info = resp.json()
        user = oauth.google.userinfo() 
        print(user_info)
        # uses openid endpoint to fetch user info
        # Here you use the profile/user data that you got and query your database find/register the user
        # and set ur own data in the session not the profile from google
        ConversationHandler.process_user_details(user_info, token)
        username = user_info.get('email')
        firstname = user_info.get('given_name')
        lastname = user_info.get('family_name')
        login_type = 'Google'
        current_date = datetime.now()
        
        #-----create user and the record user login both fun are same----------
        
        user_management.create_user(username,firstname,lastname,login_type)
        # user_management.upsert_user(username,firstname,lastname,login_type)

        audit.record_user_login(login_type, username, current_date)
        audit.record_audit_event( user_id = username, action = "Login", action_ts = current_date, action_status = "Success", action_error = None, action_details = "User Logged in",creation_ts=current_date,update_ts= current_date)
        
        return redirect(f"http://127.0.0.1:3000/chat")
    
    except Exception as e:
        # Log the error using record_audit_event
        username = user_info.get('email', 'Unknown')
        current_date = datetime.now()

        audit.record_audit_event(
            user_id=username,
            action="Login",
            action_ts=current_date,
            action_status="error",
            action_error=str(e),
            action_details="User login failed",
            creation_ts=current_date,
            update_ts=current_date
        )

        # Handle the exception or redirect to an error page
        return f"Error: {str(e)}"
    
    try:
        google = oauth.create_client("google")  # create the google oauth client
        token = (
            google.authorize_access_token()
        )  # Access token from google (needed to get user info)
        resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
        user_info = resp.json()
        user = oauth.google.userinfo() 
        print(user_info)
        # uses openid endpoint to fetch user info
        # Here you use the profile/user data that you got and query your database find/register the user
        # and set ur own data in the session not the profile from google
        ConversationHandler.process_user_details(user_info, token)
        username = user_info.get('email')
        firstname = user_info.get('given_name')
        lastname = user_info.get('family_name')
        login_type = 'Google'
        current_date = datetime.now()
        
        #-----create user and the record user login both fun are same----------
        
        user_management.create_user(username,firstname,lastname,login_type)
        # user_management.upsert_user(username,firstname,lastname,login_type)

        audit.record_user_login(login_type, username, current_date)
        audit.record_audit_event( user_id = username, action = "Login", action_ts = current_date, action_status = "Success", action_error = None, action_details = "User Logged in",creation_ts=current_date,update_ts= current_date)
        
        return redirect(f"http://127.0.0.1:3000/chat")
    
    except Exception as e:
        # Log the error using record_audit_event
        username = user_info.get('email', 'Unknown')
        current_date = datetime.now()

        audit.record_audit_event(
            user_id=username,
            action="Login",
            action_ts=current_date,
            action_status="error",
            action_error=str(e),
            action_details="User login failed",
            creation_ts=current_date,
            update_ts=current_date
        )

        # Handle the exception or redirect to an error page
        return f"Error: {str(e)}"
    
@app.route("/login", methods=["GET", "POST"])
def login():
    """
    Initiate the user login process.

    This route sets up the session properties and redirects the user to Google's OAuth consent page.

    Returns:
         The redirection response to Google's OAuth 2.0 consent page.
    """
    app.config["SESSION_COOKIE_NAME"] = "google-login-session"
    app.config["SESSION_PERMANENT"] = True
    google = oauth.create_client("google")  # create the google oauth client
    redirect_uri = url_for("authorize", _external=True)
    return google.authorize_redirect(redirect_uri)

#------------------------Chat


#------------------------Chat history api--------------------

#------------------------Chat history api--------------------

@app.route("/delete_chat", methods=["POST"])
def delete_chat():
    """
    Endpoint to delete a chat for a specific user.

    Parameters:
    - None (Uses data from the request payload)

    Returns:
    - JSON: Result of the chat deletion.
    """
    """
    Endpoint to delete a chat for a specific user.

    Parameters:
    - None (Uses data from the request payload)

    Returns:
    - JSON: Result of the chat deletion.
    """
    username= ConversationHandler.session['profile']['email']
    data = request.get_json(force =True)
    print("data...",data)
    return jsonify(chat_history.delete_chat(username,data))
    print("data...",data)
    return jsonify(chat_history.delete_chat(username,data))
   

@app.route("/save_chat", methods=["POST"])
def save_chat():
    """
    Endpoint to save a chat for a specific user.

    Parameters:
    - None (Uses data from the request payload)

    Returns:
    - JSON: Result of saving the chat.
    """
    """
    Endpoint to save a chat for a specific user.

    Parameters:
    - None (Uses data from the request payload)

    Returns:
    - JSON: Result of saving the chat.
    """
    username= ConversationHandler.session['profile']['email']
    # username = session.get("profile", {}).get("email") 
    data = request.get_json(force=True)
    print("***************************************************************",data)
    return chat_history.save_chat(username,data)
    print("***************************************************************",data)
    return chat_history.save_chat(username,data)


@app.route("/get_chatnames", methods=["GET"])
def get_chats_for_user():
    """
    Endpoint to get chat names for a specific user.

    Parameters:
    - None

    Returns:
    - JSON: List of chat names for the user.
    """
def get_chats_for_user():
    """
    Endpoint to get chat names for a specific user.

    Parameters:
    - None

    Returns:
    - JSON: List of chat names for the user.
    """
    username = ConversationHandler.session['profile']['email']
    return jsonify(chat_history.get_chats_for_user(username))
    return jsonify(chat_history.get_chats_for_user(username))


@app.route("/get_messages", methods=["GET"])
def get_specific_chats():
    """
    Endpoint to get specific chat messages for a user.

    Parameters:
    - None

    Returns:
    - JSON: Specific chat messages for the user.
    """
def get_specific_chats():
    """
    Endpoint to get specific chat messages for a user.

    Parameters:
    - None

    Returns:
    - JSON: Specific chat messages for the user.
    """
    username = ConversationHandler.session.get('profile', {}).get('email')
    return (chat_history.get_specific_chats(username, ConversationHandler.session))
    return (chat_history.get_specific_chats(username, ConversationHandler.session))

   
@app.route("/get_chatnames_api", methods=["POST"])
def set_chatnames():   
    """
    Endpoint to set chat names for a specific user.

    Parameters:
    - None (Uses data from the request payload)

    Returns:
    - JSON: Result of setting chat names.
    """
    """
    Endpoint to set chat names for a specific user.

    Parameters:
    - None (Uses data from the request payload)

    Returns:
    - JSON: Result of setting chat names.
    """
    data = request.get_json()
    return chat_history.set_chatnames(ConversationHandler.session,data)


#---------------------User management api-----------

@app.route("/dz/assistant/users/list", methods=["GET"])
def get_users_list():
    """
    Endpoint to get a list of users.

    Parameters:
    - None

    Returns:
    - JSON: List of users.
    """
    return user_management.get_users_list()

@app.route("/dz/assistant/users/details", methods=["GET"])
def get_user_details():
    """
    Endpoint to get details of a specific user.

    Parameters:
    - None (Uses user_name from session)

    Returns:
    - JSON: Details of the user.
    """
    user_name = ConversationHandler.session.get('profile', {}).get('email')
    result = user_management.get_user_details(user_name)
    if result:
        return result
    else:
        return ({'error': 'User details not found'}), 404  # Return a 404 status for not found
  
#-----------------metering api ---------------------
@app.route("/dz/assistant/metering/get_total_tokens_count_for_user", methods=["GET"])
def get_total_tokens_count_for_user():
    """
    Endpoint to get the total token count for a user.

    Parameters:
    - None (Uses user_name from session)

    Returns:
    - JSON: Total token count for the user.
    """
    username = ConversationHandler.session.get('profile', {}).get('email')
    result = metering.get_total_tokens_count_for_user(username)
    print("resultttt...",result)
    return jsonify(result)

@app.route("/dz/assistant/metering/get_tokens_count_for_user_in_timerange", methods=["GET"])
def get_tokens_count_for_user_in_timerange():
    """
    Endpoint to get token count for a user in a specified time range.

    Parameters:
    - None (Uses user_name from session)
    - Query Parameter: time_range (e.g., last_3_months)

    Returns:
    - JSON: Token count for the user in the specified time range.
    """
    username = ConversationHandler.session.get('profile', {}).get('email')
    timerange = request.args.get('time_range')
    result = metering.get_tokens_count_for_user_in_timerange(username,timerange)
    return jsonify(result)


#-----usage limit controller api-------------------

@app.route('/dz/assistant/usage_limit_controller/get_plans_list', methods=['GET'])
def get_plans_list():
    """
    Endpoint to get a list of plans.

    Parameters:
    - None

    Returns:
    - JSON: List of plans.
    """
    plans_list = usage_limit_controller.get_plans_list()
    print(plans_list)
    return jsonify(plans_list)

# @app.route('/upsert_user_plan', methods=['POST'])
# def upsert_user_plan():
#     data = request.get_json()
#     user_id = data.get('user_id')
#     plan_id = data.get('plan_id')

#     result = usage_limit_controller.upsert_user_plan(user_id, plan_id)
#     return jsonify(result)

@app.route('/dz/assistant/usage_limit_controller/get_user_current_plan', methods=['GET'])
def get_user_current_plan():
    """
    Endpoint to get the current plan for a user.

    Parameters:
    - None (Uses user_id from session)

    Returns:
    - JSON: Current plan details for the user.
    """
    user_id = ConversationHandler.session.get('profile', {}).get('email')
    user_current_plan = usage_limit_controller.get_user_current_plan(user_id)
    return jsonify(user_current_plan)

@app.route('/dz/assistant/usage_limit_controller/get_user_plan_usage', methods=['GET'])
def get_user_plan_usage():
    """
    Endpoint to get the usage details for a user's plan.

    Parameters:
    - None (Uses user_id from session)

    Returns:
    - JSON: Usage details for the user's plan.
    """
    user_id = ConversationHandler.session.get('profile', {}).get('email')
    user_plan_usage = usage_limit_controller.get_user_plan_usage(user_id)
    return jsonify(user_plan_usage)

@app.route('/dz/assistant/usage_limit_controller/check_plan_limit_reached_for_user', methods=['GET'])
def check_plan_limit_reached_for_user():
    """
    Endpoint to check if the plan limit is reached for a user.

    Parameters:
    - None (Uses user_id from session)

    Returns:
    - JSON: Result indicating whether the plan limit is reached for the user.
    """
    user_id = ConversationHandler.session.get('profile', {}).get('email')
    plan_limit_reached = usage_limit_controller.check_plan_limit_reached_for_user(user_id)
    return jsonify(plan_limit_reached)
    return chat_history.set_chatnames(ConversationHandler.session,data)


#---------------------User management api-----------

@app.route("/dz/assistant/users/list", methods=["GET"])
def get_users_list():
    """
    Endpoint to get a list of users.

    Parameters:
    - None

    Returns:
    - JSON: List of users.
    """
    return user_management.get_users_list()

@app.route("/dz/assistant/users/details", methods=["GET"])
def get_user_details():
    """
    Endpoint to get details of a specific user.

    Parameters:
    - None (Uses user_name from session)

    Returns:
    - JSON: Details of the user.
    """
    user_name = ConversationHandler.session.get('profile', {}).get('email')
    result = user_management.get_user_details(user_name)
    if result:
        return result
    else:
        return ({'error': 'User details not found'}), 404  # Return a 404 status for not found
  
#-----------------metering api ---------------------
@app.route("/dz/assistant/metering/get_total_tokens_count_for_user", methods=["GET"])
def get_total_tokens_count_for_user():
    """
    Endpoint to get the total token count for a user.

    Parameters:
    - None (Uses user_name from session)

    Returns:
    - JSON: Total token count for the user.
    """
    username = ConversationHandler.session.get('profile', {}).get('email')
    result = metering.get_total_tokens_count_for_user(username)
    print("resultttt...",result)
    return jsonify(result)

@app.route("/dz/assistant/metering/get_tokens_count_for_user_in_timerange", methods=["GET"])
def get_tokens_count_for_user_in_timerange():
    """
    Endpoint to get token count for a user in a specified time range.

    Parameters:
    - None (Uses user_name from session)
    - Query Parameter: time_range (e.g., last_3_months)

    Returns:
    - JSON: Token count for the user in the specified time range.
    """
    username = ConversationHandler.session.get('profile', {}).get('email')
    timerange = request.args.get('time_range')
    result = metering.get_tokens_count_for_user_in_timerange(username,timerange)
    return jsonify(result)


#-----usage limit controller api-------------------

@app.route('/dz/assistant/usage_limit_controller/get_plans_list', methods=['GET'])
def get_plans_list():
    """
    Endpoint to get a list of plans.

    Parameters:
    - None

    Returns:
    - JSON: List of plans.
    """
    plans_list = usage_limit_controller.get_plans_list()
    print(plans_list)
    return jsonify(plans_list)

# @app.route('/upsert_user_plan', methods=['POST'])
# def upsert_user_plan():
#     data = request.get_json()
#     user_id = data.get('user_id')
#     plan_id = data.get('plan_id')

#     result = usage_limit_controller.upsert_user_plan(user_id, plan_id)
#     return jsonify(result)

@app.route('/dz/assistant/usage_limit_controller/get_user_current_plan', methods=['GET'])
def get_user_current_plan():
    """
    Endpoint to get the current plan for a user.

    Parameters:
    - None (Uses user_id from session)

    Returns:
    - JSON: Current plan details for the user.
    """
    user_id = ConversationHandler.session.get('profile', {}).get('email')
    user_current_plan = usage_limit_controller.get_user_current_plan(user_id)
    return jsonify(user_current_plan)

@app.route('/dz/assistant/usage_limit_controller/get_user_plan_usage', methods=['GET'])
def get_user_plan_usage():
    """
    Endpoint to get the usage details for a user's plan.

    Parameters:
    - None (Uses user_id from session)

    Returns:
    - JSON: Usage details for the user's plan.
    """
    user_id = ConversationHandler.session.get('profile', {}).get('email')
    user_plan_usage = usage_limit_controller.get_user_plan_usage(user_id)
    return jsonify(user_plan_usage)

@app.route('/dz/assistant/usage_limit_controller/check_plan_limit_reached_for_user', methods=['GET'])
def check_plan_limit_reached_for_user():
    """
    Endpoint to check if the plan limit is reached for a user.

    Parameters:
    - None (Uses user_id from session)

    Returns:
    - JSON: Result indicating whether the plan limit is reached for the user.
    """
    user_id = ConversationHandler.session.get('profile', {}).get('email')
    plan_limit_reached = usage_limit_controller.check_plan_limit_reached_for_user(user_id)
    return jsonify(plan_limit_reached)

@app.route("/logout")
def logout():
    """
    Log the user out by clearing the session.

    This route clears the session data, which includes the user's authentication and profile information.

    Returns:
        flask.Response: A JSON response indicating the session has been cleared and status code 200.
    """
    # if app.config["SESSION_COOKIE_NAME"] == "google-login-session":
    try:
        username= ConversationHandler.session['profile']['email']
        current_date = datetime.now()
        access_token = ConversationHandler.session.get("token", {}).get("access_token")
    try:
        username= ConversationHandler.session['profile']['email']
        current_date = datetime.now()
        access_token = ConversationHandler.session.get("token", {}).get("access_token")

        # Revoke the access token if available
        if access_token:
            # Send a revocation request to Google
            revoke_endpoint = "https://accounts.google.com/o/oauth2/revoke"
            params = {'token': access_token}
            requests.get(revoke_endpoint, params=params)
        # ConversationHandler.session.permanent = False 
        # Call the record_audit_event function for user logout
        audit.record_audit_event(
            user_id=username,
            action="Logout",
            action_ts=current_date,
            action_status="success",
            action_error=None,
            action_details="User Logged out",
            creation_ts=current_date,
            update_ts=current_date
        )
        ConversationHandler.session.clear()
        print("Session is cleared")
        return redirect(url_for('index'))
    except Exception as e:
        # Log the error using record_audit_event
        username = ConversationHandler.session.get('profile', {}).get('email', 'Unknown')
        current_date = datetime.now()

        audit.record_audit_event(
            user_id=username,
            action="Logout",
            action_ts=current_date,
            action_status="error",
            action_error=str(e),
            action_details="User logout failed",
            creation_ts=current_date,
            update_ts=current_date
        )

        # Handle the exception or redirect to an error page
        return f"Error: {str(e)}"
        # Revoke the access token if available
        if access_token:
            # Send a revocation request to Google
            revoke_endpoint = "https://accounts.google.com/o/oauth2/revoke"
            params = {'token': access_token}
            requests.get(revoke_endpoint, params=params)
        # ConversationHandler.session.permanent = False 
        # Call the record_audit_event function for user logout
        audit.record_audit_event(
            user_id=username,
            action="Logout",
            action_ts=current_date,
            action_status="success",
            action_error=None,
            action_details="User Logged out",
            creation_ts=current_date,
            update_ts=current_date
        )
        ConversationHandler.session.clear()
        print("Session is cleared")
        return redirect(url_for('index'))
    except Exception as e:
        # Log the error using record_audit_event
        username = ConversationHandler.session.get('profile', {}).get('email', 'Unknown')
        current_date = datetime.now()

        audit.record_audit_event(
            user_id=username,
            action="Logout",
            action_ts=current_date,
            action_status="error",
            action_error=str(e),
            action_details="User logout failed",
            creation_ts=current_date,
            update_ts=current_date
        )

        # Handle the exception or redirect to an error page
        return f"Error: {str(e)}"

