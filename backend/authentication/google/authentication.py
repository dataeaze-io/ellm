"""Module for authentication functionality."""

import functools
import secrets
from typing import Callable, Mapping, Sequence
import os
import secrets
import jwt
import requests
from authlib.integrations.flask_client import OAuth as AuthlibOAuth
from backend.authentication.core.authentication import DZAbstractAuthentication
from backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, redirect, request, session, url_for

from dotenv import load_dotenv
# Load environment variables from .env file
load_dotenv()


class DzGoogleAuth(DZAbstractAuthentication):
    """Class for handling Google OAuth authentication."""

    def __init__(
        self: "DzGoogleAuth",
        cfg: Dynaconf,
        app: Flask,
        audit: DZLLMAuditManager,
        user_management: DZUserManagement,
        session: session,
    ) -> None:
        """Initialize the DZGoogleAuth instance.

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
        self.google_oauth = AuthlibOAuth(app)
        self.google = self.google_oauth.register(
            name="google",
            client_id=cfg["AUTHENTICATION"]["GOOGLE"]["GOOGLE_CLIENT_ID"],
            client_secret=cfg["GOOGLE"]["GOOGLE_CLIENT_SECRET"],
            access_token_url=cfg["AUTHENTICATION"]["GOOGLE"]["ACCESS_TOKEN_URL"],
            access_token_params=None,
            authorize_url="https://accounts.google.com/o/oauth2/auth",
            authorize_params=None,
            redirect_uri=self.cfg["AUTHENTICATION"]["GOOGLE"]["REDIRECT_URI"],
            api_base_url="https://www.googleapis.com/oauth2/v1/",
            userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",
            client_kwargs={"scope": "openid email profile"},
            jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
        )
        self.register_routes()

    def login(self: "DzGoogleAuth") -> str:
        """Initiate the Google OAuth login process.

        Returns
        -------
            Redirect: Redirects the user to the Google OAuth authorization
            page.

        """
        try:
            self.app.config["SESSION_COOKIE_NAME"] = "google-login-session"
            self.app.config["SESSION_PERMANENT"] = True
            google = self.google_oauth.create_client("google")
            state = secrets.token_urlsafe(32)
            self.session["oauth_state"] = state
            redirect_uri = url_for("authorize", _external=True, _scheme="https")
            return google.authorize_redirect(redirect_uri, state=state)
        except KeyError as e:
            return f"Error in login: {e}"

    def logout(self: "DzGoogleAuth") -> str:
        """Log the user out and revokes access token.

        Returns
        -------
            Redirect: Redirects the user to the index page after logout.

        """
        try:
            session = self.session
            audit = self.audit
            username = session.get("profile", {}).get("email")
            access_token = session.get("token", {}).get("access_token")

            if access_token:
                revoke_endpoint = "https://accounts.google.com/o/oauth2/revoke"
                params = {"token": access_token}
                requests.get(revoke_endpoint, params=params)
            audit.handle_logout(username, None, access_token)
            session.clear()
            return redirect(url_for("index"))
        except KeyError as e:
            username = session.get("profile", {}).get("email", "Unknown")
            audit.handle_logout(username, None, access_token)
            return f"Error in logout: {e}"

    def authorize(self: "DzGoogleAuth", **kwargs: Mapping) -> str:
        """Authorize the user after successful OAuth authentication.

        Returns
        -------
            Redirect: Redirects the user to the configured redirect
            URL after authorization.

        """
        try:
            session = self.session
            audit = self.audit
            user_management = self.user_management
            returned_state = request.args.get("state")
            stored_state = session.get("oauth_state")
            if returned_state != stored_state:
                return redirect(url_for("login"))
            session.pop("oauth_state", None)
            google = self.google_oauth.create_client("google")
            token = google.authorize_access_token()
            resp = google.get("userinfo")
            user_info = resp.json()
            user = self.google_oauth.google.userinfo()
            session["profile"] = user_info
            session["token"] = token
            username = user_info.get("email")
            firstname = user_info.get("given_name")
            lastname = user_info.get("family_name")
            self.session['login_type'] = "Google"
            audit.handle_login(username, None, user_info)
            if user_info:
                user_management.create_user(username, firstname, lastname, self.session['login_type'])
                audit.record_user_login(self.session['login_type'], username)
            return redirect(session.get("incoming_url",
                    self.cfg["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"],
                ))
            # )
            # return redirect(self.cfg["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"])
        except KeyError as e:
            username = (
                user_info.get("email", "Unknown")
                if "user_info" in locals()
                else "Unknown"
            )
            audit.handle_login(username, str(e), None)
            return f"Error in authorize: {e}"

    def register_routes(self: "DzGoogleAuth") -> None:
        """Register authentication routes for Google OAuth."""
        self.app.route("/google/authorize", methods=["GET", "POST"])(self.authorize)
        self.app.route("/google/login", methods=["GET", "POST"])(self.login)
        self.app.route("/google/logout", methods=["GET", "POST"])(self.logout)

    def login_required(self: "DzGoogleAuth", f: Callable) -> Callable:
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
                a = f(*args, **kwargs)
            else:
                self.session["incoming_url"] = request.url
                a = redirect(url_for("login"))
            return a

        return decorated_function

    def login_or_token_required(self: "DzGoogleAuth", f: Callable):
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
                # if not auth_header:
                #     return jsonify({'error': 'Authorization header is missing'}), 401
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
                    SECRET_KEY = os.getenv('JWT_SECRET_KEY')
                    # decoded_token = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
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
