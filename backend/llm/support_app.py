from flask import Flask, redirect, url_for, session, jsonify, request,abort
# from flask_session import Session
# from authlib.integrations.flask_client import OAuth as google
# from flask_oauthlib.client import OAuth as azure

from werkzeug.middleware.proxy_fix import ProxyFix
import boto3
import logging
import io 
# import Config.constants as cfg
# from Wrapper.llm_ticket_wrapper import LLMDocumentStateWrapper
# from Processor.llm_ticket_processor import LLMDocumentStateProcessor
import os
import json
# from app.authentication.auth_decorator import login_required
import datetime
import requests
from app.support_functional_blocks.issue_wrapper import Issuewrapper
from app.functional_blocks.conversation_handler import ConversationHandler
from app.support_functional_blocks.support_dashboard import SupportDashboard
issue_w = Issuewrapper()
chat1 = ConversationHandler()

support_dashboard = SupportDashboard()

app = Flask(__name__,
            static_folder='/home/user/LLM/dz/supportfront/build/build',
            static_url_path='/')
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"

# Session(app)
app.secret_key = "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k8B"
# google_oauth = google(app)
# azure_oauth=azure(app)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

def allow_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers[
        "Access-Control-Allow-Headers"
    ] = "Content-Type"  # Add Content-Type header
    return response

# handler = logging.StreamHandler()
# handler.setLevel(logging.INFO)
# app.logger.addHandler(handler)
# s3 = boto3.client("s3", aws_access_key_id=cfg.AWS_ACCESS_KEY,
#                   aws_secret_access_key=cfg.AWS_SECRET_ACCESS_KEY)
# s3_bucket_name = cfg.BUCKET_NAME
# s3_prefix_path = cfg.S3_PREFIX_TICKET


# Wrapperobject = LLMDocumentStateWrapper()
# processorobject = LLMDocumentStateProcessor()

app.after_request(allow_cors)
# google = google_oauth.register(
#     name="google",
#     client_id=cfg.GOOGLE_CLIENT_ID,
#     client_secret=cfg.GOOGLE_CLIENT_SECRET,
#     access_token_url="https://accounts.google.com/o/oauth2/token",
#     access_token_params=None,
#     authorize_url="https://accounts.google.com/o/oauth2/auth",
#     authorize_params=None,
#     redirect_uri="http://127.0.0.1:5000/authorize",
#     api_base_url="https://www.googleapis.com/oauth2/v1/",
#     userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",  # This is only needed if using openId to fetch user info
#     client_kwargs={"scope": "openid email profile"},
#     jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
# )
# # Microsoft OAuth configuration
# Azure = azure_oauth.remote_app(
#     'microsoft',
#     consumer_key=cfg.MICROSOFT_CONSUMER_KEY,
#     consumer_secret=cfg.MICROSOFT_CONSUMER_SECRET,
#     request_token_params={'scope': 'User.Read User.ReadBasic.All'},
#     base_url='https://graph.microsoft.com/v1.0/',
#     request_token_url=None,
#     access_token_method='POST',
#     access_token_url='https://login.microsoftonline.com/common/oauth2/v2.0/token',
#     authorize_url='https://login.microsoftonline.com/common/oauth2/v2.0/authorize',
# )



# @app.route('/azure-login')
# def azure_login():
#     """
#     Initiate the user login process for Azure.

#     This route sets up the session properties and redirects the user to Microsoft's OAuth consent page.

#     Returns:
#         The redirection response to Microsoft's OAuth consent page.
#     """
#     app.config["SESSION_COOKIE_NAME"] = "microsoft-login-session"
#     app.config["SESSION_PERMANENT"] = True
#     redirect_uri = url_for('authorized', _external=True, _scheme='http')
#     print(f"Redirect URI: {redirect_uri}")
#     return Azure.authorize(callback=redirect_uri)

# @app.route('/azurelogin/authorized')
# def authorized():
#     """
#     Handle the response after successful authorization from Microsoft.

#     This route retrieves the Microsoft access token, logs in the user, and records the user's login in the database.

#     Returns:
#         The redirection response to the chat interface if successful, or an error message if there's an issue during login.
#     """
#     response = Azure.authorized_response()
#     app.logger.info(f"Microsoft Response: {response}")
#     if response is None or 'error' in response:
#         error_description = response.get('error_description', 'No additional details.')
#         return f'Error during login: {error_description}'

#     session['microsoft_token'] = (response['access_token'], '')
#     session["authenticated"] = True
    

    
#     session.permanent=True

#     user_info = Azure.get('me')
#     email = user_info.data.get('mail')
#     username = user_info.data.get('displayName')
#     current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

#     # Record user login in your database
#     Wrapperobject.record_user_login("Microsoft", username, email, current_time)
    
#     session["profile"] = user_info.raw_data
    
#     print(user_info.raw_data)
#     redirect_uri = url_for("chat", _external=True, _scheme='http')
#     return redirect(redirect_uri)

# @Azure.tokengetter
# def get_microsoft_oauth_token():
#     """
#     Get the Microsoft OAuth token from the session.

#     This function is used by Flask-OAuthlib to retrieve the Microsoft OAuth token from the session.

#     Returns:
#         The Microsoft OAuth token.
#     """
#     token = session.get('microsoft_token')
#     app.logger.info(f"Microsoft Token from Session: {token}")
#     return token




# @app.route("/authorize")
# def authorize():
#     """
#     Handle the OAuth 2.0 authorization and obtain the user's profile.

#     This route is the callback endpoint for the OAuth process. It exchanges the authorization code
#     for an access token, fetches the user's profile information, saves it in the session, and 
#     redirects to the chat page.

#     Returns:
#          The redirection response to the chat interface of the application.
#     """
#     google = google_oauth.create_client("google")  # create the google oauth client
#     token = (
#         google.authorize_access_token()
#     )  # Access token from google (needed to get user info)
#     resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
#     user_info = resp.json()
#     user = google_oauth.google.userinfo() 
#     print(user)

#     # uses openid endpoint to fetch user info
#     # Here you use the profile/user data that you got and query your database find/register the user
#     # and set ur own data in the session not the profile from google
#     session["profile"] = user_info
#     session["authenticated"] = True
#     session["token"] = token

#     session.permanent = True  # make the session permanant so it keeps existing after broweser gets closed
#     email = session.get("profile", {}).get("email")
#     username=session.get("profile", {}).get("name")
#     current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
#     Wrapperobject.record_user_login("Google",username,email,current_time)
#     return redirect("http://127.0.0.1:5000/chat")


# @app.route("/login", methods=["GET", "POST"])
# def google_login():
#     """
#     Initiate the user login process.

#     This route sets up the session properties and redirects the user to Google's OAuth consent page.

#     Returns:
#          The redirection response to Google's OAuth 2.0 consent page.
#     """
#     app.config["SESSION_COOKIE_NAME"] = "google-login-session"
#     app.config["SESSION_PERMANENT"] = True
#     google = google_oauth.create_client("google")  # create the google oauth client
#     redirect_uri = url_for("authorize", _external=True)
#     print(redirect_uri)
#     return google.authorize_redirect(redirect_uri)
    
# @app.route("/logout")
# def logout():
#     """
#     Log the user out by clearing the session.

#     This route clears the session data, which includes the user's authentication and profile information.

#     Returns:
#         flask.Response: A JSON response indicating the session has been cleared and status code 200.
#     """
#     if app.config["SESSION_COOKIE_NAME"] == "google-login-session":
#         username = session.get("profile", {}).get("email")
#         print(username)
#         print(session)

#         access_token = session.get("token", {}).get("access_token")

#         # Revoke the access token if available
#         if access_token:
#             # Send a revocation request to Google
#             revoke_endpoint = "https://accounts.google.com/o/oauth2/revoke"
#             params = {'token': access_token}
#             requests.get(revoke_endpoint, params=params)
#         session.permanent = False 
#         session.clear()
#         print("Session is cleared")
#         return redirect(url_for('login_page'))
#     else:
#         print("in microsoft session logout")
#         # username = dict(session).get("profile").get("mail")
#         # print(username)
#         print(session)
       
#         session.clear()
#         print("Session is cleared")
#         # session.pop('microsoft_token', None)


#         return redirect(url_for('login_page'))

@app.route("/chat")
# @login_required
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
# @login_required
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
# @login_required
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
# @login_required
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
# @login_required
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
def login_page():
    """
    Serve the login page static file.

    This route is accessible without authentication and provides the user with
    the login.js static file, which contains the necessary frontend components
    for the user to perform login operations.

    Returns:
        The static file 'index.html' that contains the login page.
    """
    return app.send_static_file("index.html")




# @app.route("/upload_doc", methods=["POST"])
# def upload_issue_ticket():
#     """
#     Handle the file upload for issue ticket.

#     This route uploads the files to an S3 bucket and returns a JSON response.

#     Returns:
#         A JSON response indicating the status of the file upload.
#     """
#     session.permanent = True
#     documents = request.files.getlist("documents")
#     for document in documents:
#         session['doc_name'] = document.filename
#         file_obj = io.BytesIO(document.read())

#         # Upload the file to S3
#         s3.upload_fileobj(file_obj, s3_bucket_name, f"{s3_prefix_path}/{document.filename}")

#     # After successfully downloading the file, you can now redirect
#     return jsonify({"status": "SUCCESS", "doc_unique_id": "12345", "message": "Success!"})

@app.route('/set_filename_session', methods=['POST'])
def set_filename_session():
    """
    Set the filename in the session.

    This route sets the filename in the session based on the request JSON.

    Returns:
        A JSON response indicating the status of setting the filename in the session.
    """

    if not request.json or 'filename' not in request.json:
        abort(400)
    session['doc_name'] = request.json['filename']
    # Add any additional processing if necessary

    return jsonify({'status': 'success', 'message': 'Filename set in session'}), 200


@app.route('/get_ticketdetails', methods=['GET'])
def get_ticketdetails():
    """
    Retrieve ticket details based on the stored document name in the session.

    Returns:
        A JSON response containing ticket details.
    """
    docstack_name = session.get('doc_name')
    # Extracting the ID from the JSON file name (assuming the format is 'id.json')
    # doc_id = int(docstack_name.split('.')[0])
    result_dict=issue_w.ticket_information(docstack_name)
    print(result_dict)
    return jsonify(result_dict)


@app.route('/get_reference_document', methods=['GET'])
def get_reference_document_ticket():
    """
    Retrieve a reference document related to the current session's document.

    This route downloads a document from an S3 bucket, loads it, and initiates a chat conversation
    based on the content of the document.

    Returns:
        A JSON response containing the result of the chat conversation.
    """
    docstack_name = session.get('doc_name')
    result= issue_w.ticket_reference_docs(docstack_name)
    print("@!@@@@@@@@@@@")
    print(result)

    return result

@app.route('/get_document_name', methods=['GET'])
def get_reference_document_chat():
    """
    Retrieve a document based on a given chat conversation.

    This route initiates a chat conversation based on the provided text and returns the response.

    Returns:
        A JSON response containing the response of the chat conversation.
    """
    print('$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$')
    question = request.args.get('text')
    print(question)

    ans=issue_w.issue_rag_response(str(question))
    # print(ans)
    return ans



@app.route("/summary",methods=["GET"])
def get_short_brief_summary_ticket():
    docstack_name = session.get('doc_name')
   
    one_line_summary=issue_w.get_short_brief_summary(docstack_name)
    response = {
        "response1": [one_line_summary[0]], 
        "response2": one_line_summary[1], 
    }

    return jsonify(response)


@app.route("/doc_analyser/docstack/similarticket", methods=["GET"])
def get_similar_document_stacks_endpoint():
    docstack_name = session.get('doc_name')
    final_result = issue_w.get_simiar_ticket(docstack_name)
    response_data = {
        "similar_documents": final_result,
    }

    # Ensure that the "similar_documents" value is a proper JSON array
    response_data["similar_documents"] = json.loads(response_data["similar_documents"])

    return jsonify(response_data)


@app.route("/llm/browse/search", methods=["POST"])
def list_view_search_documents():
    """
    Perform a search for documents in list view.

    This route takes JSON data containing categories, sub-categories, and a search string.
    It returns a JSON response containing the results of both similar and semantic searches.

    Returns:
        A JSON response containing the results of similar and semantic searches.
    """
    data = request.get_json()
    # print(data)
    categories = data.get("categories")
    sub_categories = data.get("sub_categories") 
    search_string = data.get("search_string")
    response = issue_w.browse_rapper(categories,'', search_string)
    return response
    # response_data = {
    #         'Similar_search': Wrapperobject.list_view_search_documents(categories, sub_categories, search_string),
    #         'Semantic_search': Wrapperobject.list_view_semantic_search_documents(categories, sub_categories, search_string),
           
    #     }
    
    # documents = Wrapperobject.list_view_search_documents(categories, sub_categories, search_string)
    # print("documetns are",documents)
    # return jsonify({
    #         "status": "success",
    #         "data": {
    #             "documents": [{'Issue_id': '1977087970', 'Issue_Title': 'Wacky floating point behavior while Wifi+BLE are running. (IDFGH-11379)', 'Issue_status': 'closed', 'Issue_link': 'https://github.com/espressif/esp-idf/issues/12522', 'Issue_Creation_Date': datetime.datetime(2023, 11, 4, 0, 56, 47), 'Issue_Closed_Date': datetime.datetime(2023, 11, 4, 4, 51, 26)}, {'Issue_id': '1499460043', 'Issue_Title': "wifi multiple antenna switch GPIO doesn't work on ESP32-S3 (IDFGH-8972)", 'Issue_status': 'closed', 'Issue_link': 'https://github.com/espressif/esp-idf/issues/10385', 'Issue_Creation_Date': datetime.datetime(2022, 12, 16, 2, 24, 55), 'Issue_Closed_Date': datetime.datetime(2023, 11, 1, 10, 5, 48)}, {'Issue_id': '1958805364', 'Issue_Title': 'esp32c6 device is unreachable (bcn_timeout) if running in STA mode with WIFI_PS_MIN_MODEM (IDFGH-11303)', 'Issue_status': 'closed', 'Issue_link': 'https://github.com/espressif/esp-idf/issues/12454', 'Issue_Creation_Date': datetime.datetime(2023, 10, 24, 8, 56, 21), 'Issue_Closed_Date': datetime.datetime(2023, 11, 1, 8, 17, 57)}, {'Issue_id': '1160249844', 'Issue_Title': 'Cannot use WiFi provisioning when using another nimble example. (IDFGH-6882)', 'Issue_status': 'closed', 'Issue_link': 'https://github.com/espressif/esp-idf/issues/8502', 'Issue_Creation_Date': datetime.datetime(2022, 3, 5, 5, 36, 50), 'Issue_Closed_Date': datetime.datetime(2023, 10, 31, 15, 42, 37)}, {'Issue_id': '1845623476', 'Issue_Title': 'WIFI MESH update mesh_data_t size with received bytes when using esp_mesh_recv()  (IDFGH-10850)', 'Issue_status': 'closed', 'Issue_link': 'https://github.com/espressif/esp-idf/issues/12054', 'Issue_Creation_Date': datetime.datetime(2023, 8, 10, 17, 46, 30), 'Issue_Closed_Date': datetime.datetime(2023, 10, 27, 1, 13, 1)}]
    #         }
    #     })


# @app.route("/llm/browse/graphView", methods=['GET'])
# def Graph_view():
#     """
#     Retrieve graph data for document stacks.

#     This route fetches graph data for document stacks and returns it in a JSON response.

#     Returns:
#         A JSON response containing graph data for document stacks.
#     """

#     result=Wrapperobject.Graph_view_similar_document()
#     return jsonify({
#             "status": "success",
#             "data": {
#                 "graphdata": result
#             }
#         })


@app.route("/get-action-items", methods=["POST"])
def get_action_items_for_ticket():
    """
    Retrieve action items for a specific ticket.

    This route takes JSON data containing an issue ID and returns a JSON response
    containing the retrieved action items for the specified ticket.

    Returns:
        A JSON response containing the status and action items.
    """
    data = request.get_json()
    issue_id = data.get("issue_id")
    action_items=issue_w.get_action_items(issue_id)

    
    return jsonify({
        "status": "success",
        "action_items": action_items
    })

@app.route('/get_dashboard_data', methods=['GET'])
def get_dashboard_data():
    """
    Retrieve data for the dashboard.

    This route fetches data for the dashboard and returns it in a JSON response.

    Returns:
        A JSON response containing data for the dashboard.
    """
    result = support_dashboard.dashboard_data()
    return jsonify(result)



# if __name__ == "__main__":
#     app.config["SESSION_TYPE"] = "filesystem"
#     # sess.init_app(app)
    
#     app.run(debug = True)