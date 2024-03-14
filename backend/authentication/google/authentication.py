from authlib.integrations.flask_client import OAuth as AuthlibOAuth
import requests
from flask import url_for, redirect, request
import functools
from backend.authentication.core.authentication import DZAbstractAuthentication
import secrets

class DzGoogleAuth(DZAbstractAuthentication):
    """
    Class for handling Google OAuth authentication.

    This class inherits from DZAbstractAuthentication and provides methods for Google OAuth login, logout, and authorization.

    Attributes:
        cfg (dict): Configuration settings.
        app: The Flask application object.
        audit: The audit object.
        user_management: The user management object.
        session: The Flask session object.
        google_oauth: The Authlib OAuth client for Google OAuth.
        google: The Google OAuth client.

    Methods:
        login: Initiates the Google OAuth login process.
        logout: Logs the user out and revokes access token.
        authorize: Authorizes the user after successful OAuth authentication.
        register_routes: Registers authentication routes for Google OAuth.
    """
    def __init__(self, cfg, app, audit, user_management, session) -> None:
        """
        Initializes the DZGoogleAuth instance.

        Args:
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
        try:
            self.google_oauth = AuthlibOAuth(app)
            self.google = self.google_oauth.register(
                name="google",
                client_id=cfg['AUTHENTICATION']['GOOGLE']['GOOGLE_CLIENT_ID'],
                client_secret=cfg['GOOGLE']['GOOGLE_CLIENT_SECRET'],
                access_token_url="https://accounts.google.com/o/oauth2/token",
                access_token_params=None,
                authorize_url="https://accounts.google.com/o/oauth2/auth",
                authorize_params=None,
                redirect_uri=self.cfg['AUTHENTICATION']['GOOGLE']['REDIRECT_URI'],
                api_base_url="https://www.googleapis.com/oauth2/v1/",
                userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",  # This is only needed if using openId to fetch user info
                client_kwargs={"scope": "openid email profile"},
                jwks_uri="https://www.googleapis.com/oauth2/v3/certs"
            )
            self.register_routes()
        except Exception as e:
            print(f"Error initializing DZGoogleAuth: {e}")

    def login(self, **kwargs):
        """
        Initiates the Google OAuth login process.

        Returns:
            Redirect: Redirects the user to the Google OAuth authorization page.
        """
        try:
            self.app.config["SESSION_COOKIE_NAME"] = "google-login-session"
            self.app.config["SESSION_PERMANENT"] = True
            google = self.google_oauth.create_client("google")  # create the google oauth client
            state = secrets.token_urlsafe(32)
            self.session['oauth_state'] = state
            redirect_uri = url_for("authorize", _external=True, _scheme='https')
            return google.authorize_redirect(redirect_uri, state=state)
        except Exception as e:
            return f"Error in login: {e}"
    
    def logout(self, **kwargs):
        """
        Logs the user out and revokes access token.

        Returns:
            Redirect: Redirects the user to the index page after logout.
        """
        try:
            session = self.session
            audit = self.audit
            username = session.get('profile', {}).get('email')
            access_token = session.get("token", {}).get("access_token")

            if access_token:
                revoke_endpoint = "https://accounts.google.com/o/oauth2/revoke"
                params = {'token': access_token}
                requests.get(revoke_endpoint, params=params)
            audit.handle_logout(username,None,access_token)
            session.clear()
            print("Session is cleared")
            return  redirect(url_for('index'))
        except Exception as e:
            username = session.get('profile', {}).get('email', 'Unknown')
            audit.handle_logout(username, None, access_token)
            return f"Error in logout: {e}"
        
    def authorize(self, **kwargs): 
        """
        Authorizes the user after successful OAuth authentication.

        Returns:
            Redirect: Redirects the user to the configured redirect URL after authorization.
        """
        try:
            session = self.session
            audit = self.audit
            user_management = self.user_management
            returned_state = request.args.get('state')
            stored_state = session.get('oauth_state')
            # print('!!!!!!!!!!!!!!!',returned_state, stored_state, flush=True)
            # Check if the state parameters match
            if returned_state != stored_state:
                return "Something went wrong. Please try login again."

            # Clear the state parameter from the session
            session.pop('oauth_state', None)
            google = self.google_oauth.create_client("google")  # create the google oauth client
            token = google.authorize_access_token()  # Access token from google (needed to get user info)
            resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
            user_info = resp.json()
            user = self.google_oauth.google.userinfo() 
            # print(user_info)
            session['profile'] = user_info
            print("session profile :::",session['profile'], flush=True)
            session['token'] = token
            username = user_info.get('email')
            firstname = user_info.get('given_name')
            lastname = user_info.get('family_name')
            login_type = 'Google'
            audit.handle_login(username, None, user_info)
            if user_info:
                user_management.create_user(username,firstname,lastname,login_type)
                audit.record_user_login(login_type, username)
            return redirect(self.cfg['AUTHENTICATION']['AUTHORIZED_REDIRECT_URI'])
        except Exception as e:
            username = user_info.get('email', 'Unknown') if 'user_info' in locals() else 'Unknown'
            audit.handle_login(username, str(e), None)
            return f"Error in authorize: {e}"
        
    def register_routes(self):
        """
        Registers authentication routes for Google OAuth.
        """
        try:
            #  self.app.add_url_rule("/authorize", endpoint='authorize', view_func=self.authorize, methods=["GET", "POST"])
            #  self.app.add_url_rule("/login", endpoint='login', view_func=self.login, methods=["GET", "POST"])
            #  self.app.add_url_rule("/logout", endpoint='logout', view_func=self.logout, methods=["GET", "POST"])
            # self.app.add_url_rule(self.cfg['AUTHENTICATION']['AUTHORIZED_REDIRECT_URI'], 'authorize',self.authorize)
            # self.app.add_url_rule(self.cfg['AUTHENTICATION']['LOGIN_URI'], 'login',self.login, methods=["GET", "POST"])
            # self.app.add_url_rule(self.cfg['AUTHENTICATION']['LOGOUT_URI'], 'logout',self.logout, methods=["GET", "POST"])
            self.app.route("/authorize", methods=["GET", "POST"])(self.authorize)
            self.app.route("/login", methods=["GET", "POST"])(self.login)
            self.app.route("/logout", methods=["GET", "POST"])(self.logout)

        except Exception as e:
            print(f"Error in register_routes: {e}")


    def login_required(self,f):
        """
        Decorator to enforce login requirement for accessing certain routes.

        This decorator checks if the 'profile' key exists in the session.
        If the 'profile' key exists, it allows access to the route by calling the original function.
        If the 'profile' key does not exist, it redirects the user to the 'index' route.

        Args:
            f (function): The function to be decorated.

        Returns:
            function: The decorated function.
        """
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            print("in decorated function")
            if 'profile' in self.session.keys():
                user = self.session['profile']

                return f(*args, **kwargs)
            else:
                return redirect(url_for('index'))
        return decorated_function
