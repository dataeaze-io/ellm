"""Module for authentication functionality."""

import functools
import secrets
from typing import Callable, Mapping, Sequence

import requests
from authlib.integrations.flask_client import OAuth as AuthlibOAuth
from flask import redirect, request, url_for

from backend.authentication.core.authentication import DZAbstractAuthentication


class DzGoogleAuth(DZAbstractAuthentication):
    """Class for handling Google OAuth authentication."""

    def __init__(self: "DzGoogleAuth", **kwargs: Mapping) -> None:
        """Initialize the DZGoogleAuth instance.

        Args:
        ----
            kwargs: Key word arguments.

        """
        self.cfg = kwargs["cfg"]
        self.app = kwargs["app"]
        self.audit = kwargs["audit"]
        self.user_management = kwargs["user_management"]
        self.session = kwargs["session"]
        self.google_oauth = AuthlibOAuth(self.app)
        self.google = self.google_oauth.register(
            name="google",
            client_id=self.cfg["AUTHENTICATION"]["GOOGLE"]["GOOGLE_CLIENT_ID"],
            client_secret=self.cfg["GOOGLE"]["GOOGLE_CLIENT_SECRET"],
            access_token_url=self.cfg["AUTHENTICATION"]["GOOGLE"]["ACCESS_TOKEN_URL"],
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
                requests.get(revoke_endpoint, params=params,  timeout=100)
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
            # Check if the state parameters match
            if returned_state != stored_state:
                return "Something went wrong. Please try login again."

            # Clear the state parameter from the session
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
            login_type = "Google"
            audit.handle_login(username, None, user_info)
            if user_info:
                user_management.create_user(username, firstname, lastname, login_type)
                audit.record_user_login(login_type, username)
            return redirect(self.cfg["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"])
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
        self.app.route("/authorize", methods=["GET", "POST"])(self.authorize)
        self.app.route("/login", methods=["GET", "POST"])(self.login)
        self.app.route("/logout", methods=["GET", "POST"])(self.logout)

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
                a=f(*args, **kwargs)
            else:
                a=redirect(url_for("index"))
            return a

        return decorated_function
