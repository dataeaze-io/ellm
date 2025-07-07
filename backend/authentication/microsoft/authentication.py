"""Module for authentication functionality."""

import functools

from typing import Callable, Mapping, Sequence
import os
import re
import jwt
import time
import requests
from jwt.algorithms import RSAAlgorithm
from backend.authentication.core.authentication import DZAbstractAuthentication
from backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, redirect, request, session, url_for
from flask_oauthlib.client import OAuth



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
        self.redirect_uri = self.cfg["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"]
        self.revoke_endpoint = self.cfg["AUTHENTICATION"]["MICROSOFT"]["REVOKE_ENDPOINT"]
        self.discovery_url = self.cfg["LICENSE"]["DISCOVERY_URL"]
        self.userinfo_endpoint=self.cfg["AUTHENTICATION"]["MICROSOFT"]["USER_INFO"]
        self.error_redirect_uri = self.cfg["AUTHENTICATION"]["MICROSOFT"]["ERROR_REDIRECT_URI"]
        self.app = app
        self.audit = audit
        self.user_management = user_management
        self.session = session
        self.azure_oauth=OAuth(app)
        self.microsoft = self.azure_oauth.remote_app(
            "microsoft",
            consumer_key=self.cfg["AUTHENTICATION"]["MICROSOFT"]["MICROSOFT_CONSUMER_KEY"],
            consumer_secret=self.cfg["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"],
            request_token_params={"scope": "openid User.Read User.ReadBasic.All"},
            base_url = self.cfg["AUTHENTICATION"]["MICROSOFT"]["BASE_URL"],
            request_token_url=None,
            access_token_method="POST",
            access_token_url=self.cfg["AUTHENTICATION"]["MICROSOFT"]["ACCESS_TOKEN_URL"],
            authorize_url=self.cfg["AUTHENTICATION"]["MICROSOFT"]["AUTHORIZE_URL"],
        )
        self.microsoft.tokengetter(self.get_microsoft_oauth_token)
        self.register_routes()
        
    def login(self) -> None:
        """Handle login functionality (currently not implemented)."""
        pass

    def logout(self) -> None:
        """Handle logout functionality (currently not implemented)."""
        pass

    def authorize(self) -> None:
        """Handle authorization functionality (currently not implemented)."""
        pass

    def login_microsoft(self) -> str:
        """Initiate the Microsoft OAuth login process.

        Returns
        -------
            Redirect: Redirects the user to the Microsoft OAuth authorization
            page.

        """
        try:
                self.app.config["SESSION_COOKIE_NAME"] = "microsoft-login-session"
                self.app.config["SESSION_PERMANENT"] = True
                #redirect_uri = url_for("authorize_microsoft", _external=True, _scheme="https")
                redirect_uri = self.cfg["AUTHENTICATION"]["MICROSOFT"]["REDIRECT_URI"]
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
            access_token = self.session['microsoft_token']
            if access_token:
                params = {"token": access_token}
                requests.get(self.revoke_endpoint, params=params)
            username = self.session.get("email","")
            self.audit.handle_logout(username, None, access_token)
            session.clear()
            response = redirect(url_for("index"))
            response.delete_cookie("microsoft-login-session")
            response.set_cookie("session", "", expires=0)
            return response
        except KeyError as e:
            username = self.session.get("email","")
            self.audit.handle_logout(username, e, access_token)
            return f"Error in logout: {e}"

    def authorize_microsoft(self):
        """Handle the response after successful authorization from Microsoft."""
        try:
            audit = self.audit
            response = self.microsoft.authorized_response()
            
            if response is None or 'error' in response:
                error_description = response.get('error_description', 'No additional details.')
                return f'Error during login: {error_description}'

            # Access token handling
            # self.session['microsoft_token'] = (response['access_token'], '')
            access_token = response.get('access_token')
            if access_token:
                self.session['microsoft_token'] = access_token
            else:
                return 'Error: Access token not found in response'

            id_token = response.get('id_token')
            self.session["id_token"] = id_token
            self.session["authenticated"] = True

            self.session.permanent=True

            user_info = self.microsoft.get("me")

            # user_info = user_info.raw_data.decode("utf-8")
            # user_info = json.loads(user_info)
            user_info = user_info.data
            # user_info = self.get_user_info(response['access_token']) 
            username = user_info.get("userPrincipalName")
            # firstname, lastname = user_info.get("displayName", "").split(' ',1)
            # display_name = user_info.get("displayName", "").split(' ')
            # firstname = display_name[0] if len(display_name) > 0 else ''
            # lastname = display_name[1] if len(display_name) > 1 else ''
            login_type = "Microsoft"
            self.session["email"]=user_info.get("userPrincipalName", "")
            self.session["user_name"]=user_info.get("displayName", "")
            self.session["profile"] = user_info
            self.session["login_type"] = "Microsoft"
            if username:
                result = self.check_invitation_and_redirect()
                # is_invited_user_response = self.user_management.is_invited_user(username)
                audit.record_user_login(login_type, username)
                return result
            else:
                return redirect(url_for("login_microsoft"))
            #redirect_uri = self.cfg["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"]
            return redirect(self.redirect_uri)
        except Exception as e:
            return f"Error: {str(e)}. Please try refreshing the page."
    
    def check_invitation_and_redirect(self) -> str:
        """Check if the user is invited and redirect accordingly.

        Returns
        -------
            Redirect or JSON: If the user is invited, redirect them to the redirect URI.
            If not invited, return an error message as a JSON response.
        """
        try:
            username = self.session.get("email")
            subscription_id = self.user_management.get_user_sub_id(username)

            # Variable to track subscription status from workflow
            is_subscription_active = False

            if subscription_id:
                self.user_management.get_user_subscription_plan_id(subscription_id)

                from backend.temporal_workflows.temporal_utils import TemporalUtils
                temporal_utils = TemporalUtils()  # Get the singleton instance
                
                workflow_status = temporal_utils.query_workflow(
                    subscription_id[0],
                    "get_current_status"
                )
                
                # Check if the status is one of the active statuses
                is_subscription_active = workflow_status in ["Subscribed", "Active"]
                print(f"Workflow subscription status for {username}: {workflow_status}", flush=True)

            # Check if the user is invited
            is_invited_user_response = self.user_management.is_invited_user(username)
            
            self.user_management.ensure_regulator_access(username=username)

            # If user is invited, redirect to the authorized URI
            if subscription_id and is_subscription_active:
                print(f"User {username} has a valid subscription.", flush=True)
                if is_invited_user_response.get("invited"):
                    print(f"User {username} is invited.", flush=True)
                    self.audit.handle_login(username,None)
                    session_token = self.user_management.update_session_activity(
                        user_name=username.lower(),
                        user_ip=str(request.remote_addr),
                    )
                    print("session token in authentication : ",session_token)
                    return redirect(self.redirect_uri)
            else:
                print(f"User {username} does not have a valid subscription.", flush=True)
                self.audit.handle_login(username,"error")
                return redirect(self.error_redirect_uri)

        except KeyError:
            return jsonify({"error": "Missing information"}), 400
        except Exception:
            return jsonify({"error": "An error occurred"}), 500


    def get_microsoft_oauth_token(self) -> str:
        """Retrieve the Microsoft OAuth token from the session.

        This method fetches the OAuth token for Microsoft stored in the session.

        Returns
        -------
        str
            The Microsoft OAuth token if it exists in the session; otherwise, returns None.

        """
        token = self.session.get("microsoft_token")
        return token
    
    def is_token_expired(self,token):
        """
        Check if the JWT token is expired.

        Parameters:
        ----------
        token : str
            The JWT token to check.

        Returns:
        -------
        bool
            True if the token is expired, False otherwise.
        """
    
        # Decode the token with verification of expiration
        decoded_token = jwt.decode(token, options={"verify_signature": False})
        expiration_time = decoded_token.get('exp')
        if expiration_time and expiration_time > time.time():
            print("Token is valid.",flush=True)
            return False
        else:
            print("Token is expired.",flush=True)
            return True


    def register_routes(self: "DzMicrosoftAuth") -> None:
        """Register authentication routes for Microsoft OAuth."""
        self.app.route("/microsoft/login", methods=["GET", "POST"])(self.login_microsoft)
        self.app.route("/microsoft/authorize", methods=["GET", "POST"])(self.authorize_microsoft)
        self.app.route("/microsoft/logout", methods=["GET", "POST"])(self.logout_microsoft)
        self.app.route("/microsoft/check_invitation", methods=["GET"])(self.check_invitation_and_redirect)
        
    def sanitize_input(self,url):
        # Allow only alphanumeric characters, hyphens, underscores, periods, colons, and slashes
        return re.sub(r'[^a-zA-Z0-9\-_.:/]', '', url)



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
            self.session["incoming_url"] = request.url
            return redirect(url_for("login_microsoft"))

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
        def decorated_function(*args: Sequence, **kwargs: Mapping) -> str:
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
                    if self.cfg["TOKEN"].lower() == "microsoft":
                        discovery_url = self.cfg["LICENSE"]["DISCOVERY_URL"]#os.getenv('DISCOVERY_URL')
                        discovery_url=self.sanitize_input(url=discovery_url)
                        jwks_url = requests.get(discovery_url).json()["jwks_uri"]
                        jwks = requests.get(jwks_url).json()

                        # Extract the public key from the jwks
                        kid = jwt.get_unverified_header(token)["kid"]
                        public_key = None
                        for key in jwks["keys"]:
                            if key["kid"] == kid:
                                public_key = RSAAlgorithm.from_jwk(key)
                                break
                        decoded_token = jwt.decode(token, public_key, algorithms=["RS256"], audience=self.cfg["LICENSE"]["AUDIENCE"])
                        request.decoded_token = decoded_token 
                        request.id_token = token
                    else:
                        secret_key = os.getenv("JWT_SECRET_KEY")
                        decoded_token = jwt.decode(token, secret_key, algorithms=["HS256"])
                        request.decoded_token = (
                            decoded_token  # Store the decoded token in the request object
                        )
                    request.id_token = token
                    return f(*args, **kwargs)
                except jwt.ExpiredSignatureError:
                    return jsonify({"error": "Token has expired"}), 401
                except jwt.InvalidTokenError:
                    return jsonify({"error": "Invalid token"}), 401

            # Return 200 OK if the session or token is valid
            return "", 200

        return decorated_function

    def get_user_info(self,access_token):
            # userinfo_endpoint=self.cfg["AUTHENTICATION"]["MICROSOFT"]["USER_INFO"]
            # print("userinfo_endpoint:",userinfo_endpoint,flush=True)
            headers={"Authorization": f"Bearer {access_token}"}
            response = requests.get(self.userinfo_endpoint,headers=headers)
            if response.status_code==200:
                return response.json()
            else:
                print("userinfo no found")