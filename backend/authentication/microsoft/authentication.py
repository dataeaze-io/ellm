"""Module for authentication functionality."""

import functools
from typing import Callable, Mapping, Sequence
import json
import jwt
import requests
from backend.authentication.core.authentication import DZAbstractAuthentication
from backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)
import os
import secrets
from authlib.integrations.flask_client import OAuth
from flask_oauthlib.client import OAuth 

from dynaconf import Dynaconf
from flask import Flask, jsonify, redirect, request, session, url_for

from dotenv import load_dotenv
# Load environment variables from .env file
load_dotenv()

class DzMicrosoftAuth(DZAbstractAuthentication):
    """Class for handling Microsoft OAuth authentication."""

    def __init__(
        self: "DzMicrosoftAuth",
        cfg: Dynaconf,
        app: Flask,
        audit: DZLLMAuditManager,
        user_management: DZUserManagement,
        session: session,
    ) -> None:
        """Initialize the DzMicrosoftAuth instance.

        Args:
        ----
            cfg (dict): Configuration settings.
            app: The Flask application object.
            audit: The audit object.
            user_management: The user management object.
            session: The Flask session object.

        """
        self.cfg = cfg
        self.app = app
        self.audit = audit
        self.user_management = user_management
        self.session = session
        self.azure_oauth=OAuth(app)
        self.microsoft = self.azure_oauth.remote_app(
            'microsoft',
            consumer_key=self.cfg["AUTHENTICATION"]["MICROSOFT"]["MICROSOFT_CONSUMER_KEY"],
            consumer_secret=self.cfg["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"],
            request_token_params={'scope': 'User.Read User.ReadBasic.All'},
            base_url='https://graph.microsoft.com/v1.0/',
            request_token_url=None,
            access_token_method='POST',
            access_token_url=self.cfg["AUTHENTICATION"]["MICROSOFT"]["ACCESS_TOKEN_URL"],
            authorize_url=self.cfg["AUTHENTICATION"]["MICROSOFT"]["AUTHORIZE_URL"]
        )
        self.microsoft.tokengetter(self.get_microsoft_oauth_token)
        self.register_routes()
        

    def login(self):
        pass
    def logout(self):
        pass
    def authorize(self):
        pass
    def login_microsoft(self) -> str:
        """Initiate the Microsoft OAuth login process.

        Returns
        -------
            Redirect: Redirects the user to the Microsoft OAuth authorization
            page.

        """
        try:
                print("in login...",flush=True)
                self.app.config["SESSION_COOKIE_NAME"] = "microsoft-login-session"
                self.app.config["SESSION_PERMANENT"] = True
                redirect_uri = url_for('authorize_microsoft', _external=True, _scheme='https')
                print("redisrect uri:",redirect_uri,flush=True)
                return self.microsoft.authorize(callback=redirect_uri)
        except KeyError as e:
            return f"Error in login: {e}"

    def logout_microsoft(self: "DzMicrosoftAuth") -> str:
        """Log the user out and revokes access token.

        Returns
        -------
            Redirect: Redirects the user to the index page after logout.

        """
        try:
            session = self.session
            # audit = self.audit
            # username = session.get("profile", {}).get("email")
            access_token = session.get("token", {}).get("access_token")

            if access_token:
                revoke_endpoint = "https://login.microsoftonline.com/consumers/oauth2/v2.0/logout"
                params = {"token": access_token}
                requests.get(revoke_endpoint, params=params)
            # audit.handle_logout(username, None, access_token)
            session.clear()
            return redirect(url_for("index"))
        except KeyError as e:
            # username = session.get("profile", {}).get("email", "Unknown")
            # audit.handle_logout(username, None, access_token)
            return f"Error in logout: {e}"

    def authorize_microsoft(self):
        """
        Handle the response after successful authorization from Microsoft.

        This route retrieves the Microsoft access token, logs in the user, and records the user's login in the database.

        Returns:
            The redirection response to the chat interface if successful, or an error message if there's an issue during login.
        """
        try:
            audit = self.audit
            print("in authorize.....",flush=True)
            response = self.microsoft.authorized_response()
            print(response, flush=True)
            self.app.logger.info(f"Microsoft Response: {response}")
            if response is None or 'error' in response:
                error_description = response.get('error_description', 'No additional details.')
                return f'Error during login: {error_description}'

            self.session['microsoft_token'] = (response['access_token'], '')
            self.session["authenticated"] = True
            # token= self.session['microsoft_token']
            
            self.session.permanent=True

            user_info = self.microsoft.get('me')
            # print("####", user_info, flush=True)
            # ConversationHandler.process_user_details(user_info, token,session)
            # {"@odata.context":"https://graph.microsoft.com/v1.0/$metadata#users/$entity","userPrincipalName":"atharva.inamdar511@gmail.com","id":"835390663da509b2","displayName":"ATHARVA INAMDAR","surname":"INAMDAR","givenName":"ATHARVA","preferredLanguage":"en-IN","mail":"atharva.inamdar511@gmail.com","mobilePhone":null,"jobTitle":null,"officeLocation":null,"businessPhones":[]}
            user_info = user_info.raw_data.decode("utf-8")
            user_info = json.loads(user_info)
            username = user_info.get('userPrincipalName')
            firstname=user_info.get('givenName')
            lastname=user_info.get('surname')
            login_type = "Microsoft"
            self.session["profile"] = user_info
            login_type = "Microsoft"
            self.session["login_type"] = "Microsoft"
            print("--------------Microsoft login creds-------------------")
            print(user_info, flush=True)
            print(type(user_info))
            # self.audit.handle_login(username, None, user_info)
            if user_info:
                self.user_management.create_user(username,firstname,lastname,login_type)
            # user_management.upsert_user(username,firstname,lastname,login_type)
                audit.record_user_login(login_type, username)
            
            # redirect_uri = url_for("chat", _external=True, _scheme='http')
            redirect_uri = self.cfg["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"]
            return redirect(redirect_uri)
        
        except Exception as e:
                # username = user_info.data.get('userPrincipalName','unknown')
                # audit.handle_login(username,None,usr_info)
                return f"Error: {str(e)}"

  

    def get_microsoft_oauth_token(self):
        token = self.session.get('microsoft_token')
        print("in token$$$",token, flush=True)
        self.app.logger.info(f"Microsoft Token from Session: {token}")
        return token
    
    def register_routes(self: "DzMicrosoftAuth") -> None:
        """Register authentication routes for Microsoft OAuth."""
        self.app.route("/microsoft/login", methods=["GET", "POST"])(self.login_microsoft)
        self.app.route("/microsoft/authorize", methods=["GET", "POST"])(self.authorize_microsoft)
        self.app.route("/microsoft/logout", methods=["GET", "POST"])(self.logout_microsoft)


    def login_required(self: "DzMicrosoftAuth", f: Callable) -> Callable:
        """Decorate to enforce login requirement for accessing certain routes.

        This decorator checks if the 'profile' key exists in the session.

        If the 'profile' key exists, it allows access to the route by
        calling the original function.

        If the 'profile' key does not exist, it redirects the user to the
        'index' route.

        Args:
        ----
            f (function): The function to be decorated.

        Returns:
        -------
            function: The decorated function.

        """

        @functools.wraps(f)
        def decorated_function(*args: Sequence, **kwargs: Mapping) -> str:
            if "profile" in self.session:
                return f(*args, **kwargs)
            else:
                self.session["incoming_url"] = request.url
                return redirect(url_for("login"))

        return decorated_function

    def login_or_token_required(self: "DzMicrosoftAuth", f: Callable):
        """Decorate to enforce login or token requirement for accessing certain routes.
        This decorator checks if the 'profile' key exists in the session.
        If the 'profile' key exists, it allows access to the route by calling the original function.
        If the 'profile' key does not exist, it checks for a JWT token in the request.
        If a valid token is found, it allows access to the route by calling the original function.
        If neither the 'profile' key nor a valid token is found, it returns a 401 Unauthorized response.

        Args:
        ----
            f (function): The function to be decorated.

        Returns:
        -------
            function: The decorated function.

        """

        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            # Check if 'profile' key exists in session
            if "profile" in self.session:
                return f(*args, **kwargs)
            else:
                # Check for token in Authorization header
                auth_header = request.headers.get("Authorization")
                if not auth_header:
                    if request.headers.get(
                        "Accept",
                    ) and "text/html" in request.headers.get("Accept"):
                        return redirect(
                            url_for("index"),
                        )  # Redirect to index if no profile in session and no token in headers

                    return (
                        jsonify({"error": "Authorization header is missing"}),
                        401,
                    )  # Error response for API call

                token = (
                    auth_header.split("Bearer ")[1]
                    if auth_header.startswith("Bearer ")
                    else None
                )

                if not token:
                    return (
                        jsonify({"error": "Token is missing in Authorization header"}),
                        401,
                    )

                try:
                    SECRET_KEY = os.getenv('JWT_SECRET_KEY')  # Use a secure method to generate or retrieve the key
                    decoded_token = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
                    request.decoded_token = (
                        decoded_token  # Store the decoded token in the request object
                    )
                    return f(*args, **kwargs)
                except jwt.ExpiredSignatureError:
                    return jsonify({"error": "Token has expired"}), 401
                except jwt.InvalidTokenError:
                    return jsonify({"error": "Invalid token"}), 401

            # Return 200 OK if the session or token is valid
            return "", 200

        return decorated_function
