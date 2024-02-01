import json
from datetime import datetime
from app.authentication.google_auth import GoogleAuth, MicrosoftAuth
from app.functional_blocks.conversation_handler import ConversationHandler
from flask import Flask, redirect, url_for, session, jsonify, request
import requests
from app.text2sql_functional_block.LLMReportsWrapper import LLMReportsWrapper
from werkzeug.middleware.proxy_fix import ProxyFix
from authlib.integrations.flask_client import OAuth
from app.authentication.auth_decorator import login_required
from app.text2sql_functional_block.user_audit_db import LLMQuestionsAuditHandler
from app.text2sql_functional_block.v5 import funtion_to_create_vectore_store
from .text2sql_wrapper import BIAssistant
import os
from dotenv import load_dotenv

from flask_session import  Session

# funtion_to_create_vectore_store()


load_dotenv()
DB_URI_TO_EXECUTE_QUERY = os.getenv('DB_URI')
db_url = os.getenv('DB_URL')
REDIRECT_URL_AFTER_LOGIN = os.getenv('REDIRECT_URL_AFTER_LOGIN')
MICROSHOT_URL_AFTER_LOGIN = os.getenv('MICROSHOT_URL_AFTER_LOGIN')
APP_SECRET_KEY = os.getenv('APP.SECRET_KEY')
REVOKE_ENDPOINT = os.getenv('REVOKE_ENDPOINT')

bi_assistant = BIAssistant(db_uri=DB_URI_TO_EXECUTE_QUERY)

db = LLMQuestionsAuditHandler(db_url=db_url)
report_wrapper = LLMReportsWrapper(db_url)
chat1 = ConversationHandler()



app = Flask(__name__,
            static_folder='../../../../frontend/build',
            static_url_path='/')
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"

Session(app)
app.secret_key = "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k8B"
oauth = OAuth(app)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
google_oauth = GoogleAuth.authorization(app)
Azure = MicrosoftAuth.authorization(app)



def allow_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers[
        "Access-Control-Allow-Headers"
    ] = "Content-Type"  # Add Content-Type header
    return response


app.after_request(allow_cors)


@app.route('/azure-login')
def azure_login():
    """
    Initiate the user login process for Azure.

    This route sets up the session properties and redirects the user to Microsoft's OAuth consent page.

    Returns:
        The redirection response to Microsoft's OAuth consent page.
    """
    app.config["SESSION_COOKIE_NAME"] = "microsoft-login-session"
    app.config["SESSION_PERMANENT"] = True
    redirect_uri = url_for('authorized', _external=True, _scheme='http')
    print(f"Redirect URI: {redirect_uri}")
    return Azure.authorize(callback=redirect_uri)


@app.route('/azurelogin/authorized')
def authorized():
    """
    Handle the response after successful authorization from Microsoft.

    This route retrieves the Microsoft access token, logs in the user, and records the user's login in the database.

    Returns:
        The redirection response to the chat interface if successful, or an error message if there's an issue during login.
    """
    response = Azure.authorized_response()
    app.logger.info(f"Microsoft Response: {response}")
    if response is None or 'error' in response:
        error_description = response.get('error_description', 'No additional details.')
        return f'Error during login: {error_description}'

    session['microsoft_token'] = (response['access_token'], '')
    session["authenticated"] = True
    token = response['access_token']

    session.permanent = True

    user_info = Azure.get('me')
    ConversationHandler.process_user_details(user_info.raw_data, token ,session)
    username = user_info.data.get('userPrincipalName')
    firstname = user_info.data.get('givenName')
    lastname = user_info.data.get('surname')
    login_type = 'Microsoft'
    # user_management.create_user(username, firstname, lastname, login_type)
    # user_management.upsert_user(username, firstname, lastname, login_type)
    user_id, _ = db.add_record_to_master(email=username, name=firstname + " " + lastname,
                                         registration_date=datetime.now())

    session["profile"] = user_info.raw_data

    print("$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$ his is raw data ", user_info.raw_data, flush=True)

    return redirect(MICROSHOT_URL_AFTER_LOGIN)


@Azure.tokengetter
def get_microsoft_oauth_token():
    """
    Get the Microsoft OAuth token from the session.

    This function is used by Flask-OAuthlib to retrieve the Microsoft OAuth token from the session.

    Returns:
        The Microsoft OAuth token.
    """
    token = session.get('microsoft_token')
    app.logger.info(f"Microsoft Token from Session: {token}")
    return token


@app.route("/authorize")
def authorize():
    """
    Handle the OAuth 2.0 authorization and obtain the user's profile.

    This route is the callback endpoint for the OAuth process. It exchanges the authorization code
    for an access token, fetches the user's profile information, saves it in the session, and
    redirects to the chat page.

    Returns:
         The redirection response to the chat interface of the application.
    """
    google = google_oauth.create_client("google")  # create the google oauth client
    token = (
        google.authorize_access_token()
    )  # Access token from google (needed to get user info)
    resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
    user_info = resp.json()
    user = google_oauth.google.userinfo()
    print("This is google loginuser info", user_info, flush=True)
    # uses openid endpoint to fetch user info
    # Here you use the profile/user data that you got and query your database find/register the user
    # and set ur own data in the session not the profile from google
    # ConversationHandler.process_user_details(user_info.raw_data, token ,session)
    ConversationHandler.process_user_details(user_info, token ,session)
    username = user_info.get('email')
    print("username..", username)
    firstname = user_info.get('given_name')
    print("firstname..", firstname)
    lastname = user_info.get('family_name')
    print("lastname...", lastname)
    login_type = 'Google'

    user_id, _ = db.add_record_to_master(email=username, name=firstname + " " + lastname,
                                         registration_date=datetime.now())
    return redirect(REDIRECT_URL_AFTER_LOGIN)


@app.route("/login", methods=["GET", "POST"])
def google_login():
    # chat1 = ConversationHandler(session)

    """
    Initiate the user login process.

    This route sets up the session properties and redirects the user to Google's OAuth consent page.

    Returns:
         The redirection response to Google's OAuth 2.0 consent page.
    """
    app.config["SESSION_COOKIE_NAME"] = "google-login-session"
    app.config["SESSION_PERMANENT"] = True
    google = google_oauth.create_client("google")  # create the google oauth client
    redirect_uri = url_for("authorize", _external=True)
    print(redirect_uri)
    return google.authorize_redirect(redirect_uri)


@app.route("/logout")
def logout():
    """
    Log the user out by clearing the session.

    This route clears the session data, which includes the user's authentication and profile information.

    Returns:
        flask.Response: A JSON response indicating the session has been cleared and status code 200.
    """
    if app.config["SESSION_COOKIE_NAME"] == "google-login-session":
        try:

            # access_token = ConversationHandler.session.get("token", {}).get("access_token")
            access_token = session.get("token", {}).get("access_token")

            # Revoke the access token if available
            if access_token:
                # Send a revocation request to Google
                revoke_endpoint = REVOKE_ENDPOINT
                params = {'token': access_token}
                requests.get(revoke_endpoint, params=params)

            # ConversationHandler.session.clear()
            session.clear()
            print("Session is cleared")
            return redirect(url_for('index'))

        except Exception as e:

            # Handle the exception or redirect to an error page
            return f"Error: {str(e)}"
    else:
        try:
            # ConversationHandler.session.clear()
            session.clear()
            print("Session is cleared")
            return redirect(url_for('index'))

        except Exception as e:

            # Handle the exception or redirect to an error page
            return f"Error: {str(e)}"


@app.route("/chat")
@login_required
def chat():
    """
    Serve the chat interface static file.

    This route is protected with a login requirement, meaning that only authenticated
    users can access this page. Upon successful authentication, the user is directed
    to the chat interface provided by the chat.js static file.

    Returns:
        The static file 'index.html' that contains the chat interface.
    """


    app.logger.info(f"Session Data in Chat: {session}")
    return app.send_static_file("index.html")


@app.route("/browse")
@login_required
def browse():
    """
    Serve the chat interface static file.

    This route is protected with a login requirement, meaning that only authenticated
    users can access this page. Upon successful authentication, the user is directed
    to the chat interface provided by the chat.js static file.

    Returns:
        The static file 'index.html' that contains the chat interface.
    """
    return app.send_static_file("index.html")


@app.route("/dashboard")
@login_required
def dashboard():
    """
    Serve the chat interface static file.

    This route is protected with a login requirement, meaning that only authenticated
    users can access this page. Upon successful authentication, the user is directed
    to the chat interface provided by the chat.js static file.

    Returns:
        The static file 'index.html' that contains the chat interface.
    """
    return app.send_static_file("index.html")


@app.route("/ticketdisplay")
@login_required
def ticketdisplay():
    """
    Serve the chat interface static file.

    This route is protected with a login requirement, meaning that only authenticated
    users can access this page. Upon successful authentication, the user is directed
    to the chat interface provided by the chat.js static file.

    Returns:
        The static file 'index.html' that contains the chat interface.
    """
    return app.send_static_file("index.html")


@app.route("/ticket")
@login_required
def ticket():
    """
    Serve the chat interface static file.

    This route is protected with a login requirement, meaning that only authenticated
    users can access this page. Upon successful authentication, the user is directed
    to the chat interface provided by the chat.js static file.

    Returns:
        The static file 'index.html' that contains the chat interface./register
    """
    return app.send_static_file("index.html")


@app.route("/register")
def register():
    """
    Serve the chat interface static file.

    This route is protected with a login requirement, meaning that only authenticated
    users can access this page. Upon successful authentication, the user is directed
    to the chat interface provided by the chat.js static file.

    Returns:
        The static file 'index.html' that contains the chat interface.
    """
    return app.send_static_file("index.html")


@app.route("/")
def index():

    """
    Serve the login page static file.

    This route is accessible without authentication and provides the user with
    the login.js static file, which contains the necessary frontend components
    for the user to perform login operations.

    Returns:
        The static file 'index.html' that contains the login page.
    """
    print("this is session in / api ", session , flush=True)

    # chat1 = ConversationHandler(session)
    return app.send_static_file("index.html")


@app.route("/get_response", methods=["GET", "POST"])
def get_response():

    """
    Serve the login page static file.

    This route is accessible without authentication and provides the user with
    the login.js static file, which contains the necessary frontend components
    for the user to perform login operations.

    Returns:
        The static file 'index.html' that contains the login page.
    """

    user_input = request.json["user_input"]
    print(user_input, flush=True)
    output, is_dataframe = bi_assistant.mode_plot(user_input=user_input)

    print("############################## this is resullt Plot : ##############################", output, is_dataframe,
          flush=True)

    try:
        # profile_dict = json.loads(ConversationHandler.session.get('profile'))  # Parse string as JSON
        profile_dict = json.loads(session.get('profile'))  # Parse string as JSON
        email = profile_dict.get('userPrincipalName')
        print("THIS IS MICROSOFT EMAIL:", email, flush=True)
    except Exception as e:
        print("Error retrieving email from first method:", e, flush=True)
        # email = ConversationHandler.session.get('profile', {}).get('email')
        email = session.get('profile', {}).get('email')
        print("Using second method for email:", email, flush=True)

    user_id, _ = db.add_record_to_master(email=email, name="User Name", registration_date=datetime.now())
    db.session.commit()  # Commit changes to master_user table

    # Example: Add audit record
    query_entry_id = db.add_audit_record(user_id=user_id, query_question=user_input, is_answer_returned=True,
                                         answer_returned=is_dataframe)
    # return output
    return jsonify({"asstresponse": output,
                    "is_dataframe": is_dataframe})


@app.route("/chat_history_list")
def show_chat_history_list():
    # chat1 = ConversationHandler(session)

    print("api called", flush=True)
    try:
        # profile_dict = json.loads(ConversationHandler.session.get('profile'))  # Parse string as JSON
        profile_dict = json.loads(session.get('profile'))  # Parse string as JSON
        email = profile_dict.get('userPrincipalName')
        print("THIS IS MICROSOFT EMAIL:", email, flush=True)
    except Exception as e:
        print("Error retrieving email from first method:", e, flush=True)
        # email = ConversationHandler.session.get('profile', {}).get('email')
        email = session.get('profile', {}).get('email')
        print("Using second method for email:", email, flush=True)

    user_id, _ = db.add_record_to_master(email=email, name="User Name", registration_date=datetime.now())
    all_reports = db.get_audit_records(user_id=user_id)
    print("User ID:", user_id, "Audit Records:", all_reports, flush=True)
    all_reports_serializable = [row[0:] for row in all_reports]
    # Return the result as JSON
    return jsonify(all_reports_serializable)


    # if ConversationHandler.session.get('profile'):
    #     # profile_string = microsoft_user.decode('utf-8')  # Decode bytes to string
    #     profile_dict = json.loads(ConversationHandler.session.get('profile'))  # Parse string as JSON
    #     email = profile_dict.get('userPrincipalName')
    #     print("THIS IS MICROSOT EMAIL", email, flush=True)
    #     user_id, _ = db.add_record_to_master(email=email, name="User Name", registration_date=datetime.now())
    #     all_reports = db.get_audit_records(user_id=user_id)
    #     print("this is the user id ########:", all_reports, flush=True)
    #     all_reports_serializable = [row[0:] for row in all_reports]
    #     # Return the result as JSON
    #     return jsonify(all_reports_serializable)
    # else:
    #     email = ConversationHandler.session.get('profile', {}).get('email')
    #     print("this is email for chat history", email, flush=True)
    #     user_id, _ = db.add_record_to_master(email=email, name="User Name", registration_date=datetime.now())
    #     all_reports = db.get_audit_records(user_id=user_id)
    #     print("this is the user id ########:", all_reports, flush=True)
    #     all_reports_serializable = [row[0:] for row in all_reports]
    #     # Return the result as JSON
    #     return jsonify(all_reports_serializable)


@app.route('/create_report', methods=['POST'])
def create_report():
    try:
        data = request.json
        selected_items_text = data.get('selectedItemsText', [])
        report_name = data.get('reportName')
        report_description = None
        try:
            # profile_dict = json.loads(ConversationHandler.session.get('profile'))  # Parse string as JSON
            profile_dict = json.loads(session.get('profile'))  # Parse string as JSON
            email = profile_dict.get('userPrincipalName')
            print("THIS IS MICROSOFT EMAIL:", email, flush=True)
        except Exception as e:
            print("Error retrieving email from first method:", e, flush=True)
            # email = ConversationHandler.session.get('profile', {}).get('email')
            email = session.get('profile', {}).get('email')
            print("Using second method for email:", email, flush=True)
            print("this is email for chat history", email, flush=True)
        user_id, _ = db.add_record_to_master(email=email, name="User Name", registration_date=datetime.now())
        records = db.get_audit_records_with_query(user_id=user_id, questions=selected_items_text)
        # print("This are the records",records.question, records.,flush=True)
        report_question_answer_pairs = [(record.query_question, record.answer_returned) for record in records]
        print("this is report and ans pair ", report_question_answer_pairs, flush=True)
        new_report_id = report_wrapper.create_new_report(user_id, report_name, report_description,
                                                         report_question_answer_pairs)
        print('Selected Items Text:', selected_items_text, flush=True)
        print('Report Name:', report_name, flush=True)
        response = {'success': True, 'message': 'Report created successfully.'}
        return jsonify(response), 200
    except Exception as e:
        # Handle exceptions or errors
        print('Error:', str(e))
        response = {'success': False, 'message': 'Error creating report.'}
        return jsonify(response), 500


@app.route("/report", methods=['GET'])
@login_required
def report():
    return app.send_static_file("index.html")


@app.route("/report_list")
def show_report_list():
    try:
        # profile_dict = json.loads(ConversationHandler.session.get('profile'))  # Parse string as JSON
        profile_dict = json.loads(session.get('profile'))  # Parse string as JSON
        email = profile_dict.get('userPrincipalName')
        print("THIS IS MICROSOFT EMAIL:", email, flush=True)
    except Exception as e:
        print("Error retrieving email from first method:", e, flush=True)
        # email = ConversationHandler.session.get('profile', {}).get('email')
        email = session.get('profile', {}).get('email')
        print("Using second method for email:", email, flush=True)
    user_id, _ = db.add_record_to_master(email=email, name="User Name", registration_date=datetime.now())
    print("THIS IN REPORT NAME EMAIL IS ", email, user_id, flush=True)
    all_reports = report_wrapper.get_all_reports(user_id)
    return jsonify(all_reports)


@app.route("/get_response_report", methods=["GET", "POST"])
def get_response_report():
    user_input = request.json["user_input"]
    print("this is user input in report ", user_input, flush=True)
    report_id = report_wrapper.get_report_ids_by_name(user_input)
    print("the report id is ", report_id, flush=True)
    specific_report_id = report_id[-1]
    question_query = report_wrapper.get_report_quetions_and_queries(specific_report_id)
    print(" this is question and query ", question_query, flush=True)
    result_data = bi_assistant.mode_report(question_query)
    print("##########################################################", flush=True)
    print("this is final result data ", result_data.data, flush=True)
    return result_data
