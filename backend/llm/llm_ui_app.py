import app.config.config as cfg

from app.core.vector_db_handler import VectorDBHandler
from app.functional_blocks.prompt_manager import PromptManager
from app.functional_blocks.conversation_handler import ConversationHandler
from app.core.vector_creator import VectorCreator
from app.authentication.google_auth import GoogleAuth
# from app.non_functional_block.chat_history.llm_core_chat_history_manager_wrapper import llm_core_chat_history_manager_wrapper
from app.functional_blocks.prompt_wrapper import PromptWrapper
from app.non_functional_block.chat_history.llm_core_chat_history_manager_wrapper import ChatHistoryWrapper
from app.non_functional_block.user_management.user_management_wrapper import UserManagementWrapper
from datetime import datetime

# vc = VectorCreator()
# db = VectorDBHandler(vc.emb_model)

pr = PromptWrapper()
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

google_oauth = GoogleAuth.authorization(app)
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
    google = google_oauth.create_client("google")  # create the google oauth client
    token = (
        google.authorize_access_token()
    )  # Access token from google (needed to get user info)
    resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
    user_info = resp.json()
    user = google_oauth.google.userinfo() 
    print(user)
    # uses openid endpoint to fetch user info
    # Here you use the profile/user data that you got and query your database find/register the user
    # and set ur own data in the session not the profile from google
    ConversationHandler.process_user_details(user_info, token)
    username = user_info.get('email')
    print("username..",username)
    firstname = user_info.get('given_name')
    print("firstname..",firstname)
    lastname = user_info.get('family_name')
    print("lastname...",lastname)
    login_type = 'Google'
    user_management.create_user(username,firstname,lastname,login_type)
    user_management.upsert_user(username,firstname,lastname,login_type)
    
    # session["profile"] = user_info
    # session["authenticated"] = True
    # session["token"] = token
    # session.permanent = True  # make the session permanant so it keeps existing after broweser gets closed
    return redirect(f"http://127.0.0.1:5000/chat")

@app.route("/login", methods=["GET", "POST"])
def login():
    """
    Initiate the user login process.

    This route sets up the session properties and redirects the user to Google's OAuth consent page.

    Returns:
         The redirection response to Google's OAuth 2.0 consent page.
    """

    print("******************************************************8")

    app.config["SESSION_COOKIE_NAME"] = "google-login-session"
    app.config["SESSION_PERMANENT"] = True
    google = google_oauth.create_client("google")  # create the google oauth client
    redirect_uri = url_for("authorize", _external=True)
    return google.authorize_redirect(redirect_uri)

#------------------------Chat

# chat = ChatHistoryWrapper()

@app.route("/delete_chat", methods=["POST"])
def delete_chat():
    username= ConversationHandler.session['profile']['email']
    data = request.get_json(force =True)
    
    return jsonify(chat.delete_chat(username,data))
   

@app.route("/save_chat", methods=["POST"])
def save_chat():
    username= ConversationHandler.session['profile']['email']
    # username = session.get("profile", {}).get("email") 
    data = request.get_json(force=True)
    print("data-------",data)
    return chat.save_chat(username,data)


@app.route("/get_chatnames", methods=["GET"])
def get_firstnames():
    username = ConversationHandler.session['profile']['email']
    return jsonify(chat.get_chats_for_user(username))


@app.route("/get_messages", methods=["GET"])
def get_messages():
    username = ConversationHandler.session.get('profile', {}).get('email')
    return (chat.get_specific_chats(username, ConversationHandler.session))

   
@app.route("/get_chatnames_api", methods=["POST"])
def set_chatnames():   
    data = request.get_json()
    print("data****",data)
    return chat.set_chatnames(ConversationHandler.session,data)

@app.route("/logout")
def logout():
    """
    Log the user out by clearing the session.

    This route clears the session data, which includes the user's authentication and profile information.

    Returns:
        flask.Response: A JSON response indicating the session has been cleared and status code 200.
    """
    # if app.config["SESSION_COOKIE_NAME"] == "google-login-session":
    username = session.get("profile", {}).get("email")
    print(username)
    print(session)

    access_token = session.get("token", {}).get("access_token")

    # Revoke the access token if available
    if access_token:
        # Send a revocation request to Google
        revoke_endpoint = "https://accounts.google.com/o/oauth2/revoke"
        params = {'token': access_token}
        requests.get(revoke_endpoint, params=params)
    session.permanent = False 
    session.clear()
    print("Session is cleared")
    return redirect(url_for('index'))

