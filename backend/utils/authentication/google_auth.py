from authlib.integrations.flask_client import OAuth as AuthlibOAuth
# from utils.functional_blocks.conversation_handler import DZConversationHandler
# from flask_oauthlib.client import OAuth as azure
import requests
from flask import url_for, redirect
from utils.authentication.authentication import DZAbstractAuthentication
# from flask import session
from functools import wraps

class DZGoogleAuth(DZAbstractAuthentication):
    def __init__(self, cfg, app, audit, user_management, session) -> None:
        self.app = app
        self.audit = audit
        self.user_management = user_management
        self.session = session
        self.google_oauth = AuthlibOAuth(app)
        # app.config["SESSION_COOKIE_NAME"] = "google-login-session"
        # app.config["SESSION_PERMANENT"] = True
        self.google = self.google_oauth.register(
            name="google",
            client_id=cfg.GOOGLE_CLIENT_ID,
            client_secret=cfg.GOOGLE_CLIENT_SECRET,
            access_token_url="https://accounts.google.com/o/oauth2/token",
            access_token_params=None,
            authorize_url="https://accounts.google.com/o/oauth2/auth",
            authorize_params=None,
            redirect_uri="http://127.0.0.1:5000/authorize",
            api_base_url="https://www.googleapis.com/oauth2/v1/",
            userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",  # This is only needed if using openId to fetch user info
            client_kwargs={"scope": "openid email profile"},
            jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
        )
        self.register_routes()

    def login(self, **kwargs):
        self.app.config["SESSION_COOKIE_NAME"] = "google-login-session"
        self.app.config["SESSION_PERMANENT"] = True
        google = self.google_oauth.create_client("google")  # create the google oauth client
        redirect_uri = url_for("authorize", _external=True)
        return google.authorize_redirect(redirect_uri)
    
    def logout(self, **kwargs):
        # session = kwargs["session"]
        # audit = kwargs["audit"]
        session = self.session
        audit = self.audit
        try:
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
            username = session.get('profile', {}).get('email')        
            audit.handle_logout(username,None,access_token)
            return f"Error: {str(e)}"
        
    def authorize(self, **kwargs): 
        # session = kwargs["session"]
        # audit = kwargs["audit"]
        # user_management = kwargs["user_management"]
        session = self.session
        audit = self.audit
        user_management = self.user_management
        try:
            google = self.google_oauth.create_client("google")  # create the google oauth client
            token = (
                google.authorize_access_token()
            )  # Access token from google (needed to get user info)
            resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
            user_info = resp.json()
            user = self.google_oauth.google.userinfo() 
            print(user_info)
            self.session['profile'] = user_info
            self.session['token'] = token
            # self.process_user_details(user_info, token, session)
            username = user_info.get('email')
            firstname = user_info.get('given_name')
            lastname = user_info.get('family_name')
            login_type = 'Google'
            audit.handle_login(username, None, user_info)
            if user_info:
                user_management.create_user(username,firstname,lastname,login_type)
                audit.record_user_login(login_type, username)
            
            return redirect("http://127.0.0.1:3000/chat")
        
        except Exception as e:
            username = user_info.get('email', 'Unknown') if 'user_info' in locals() else 'Unknown'
            audit.handle_login(username, str(e), None)
            return f"Error: {str(e)}"
        
    def register_routes(self):
        self.app.route("/authorize")(self.authorize)
        self.app.route("/login", methods=["GET", "POST"])(self.login)
        self.app.route("/logout", methods=["GET", "POST"])(self.logout)


    # @staticmethod
    # def login_required(self,f):
    #     print("function for login required:-",f, flush=True)
    #     @wraps(f)
    #     def decorated_function(*args, **kwargs):
    #         print("in decorated_function", flush=True)
    #         if 'profile' in self.session.keys():
    #             user = self.session['profile']
    #             print(user, flush=True)
    #             return f(*args, **kwargs)
    #         else:
    #             return redirect(url_for('index'))
    #     print("bfore decorated_function", flush=True)
    #     return decorated_function

    # def login(self):
    #     return self.authorizer.login()
    
    # def authorize(self):
    #     return self.authorizer.authorize(session= session, audit=self.audit, user_management= self.user_management)
        
    # def logout(self):
    #     return self.authorizer.logout(session=session, audit = self.audit)

        # return super().register_routes(**kwargs)
        
    # def process_user_details(self, user_info, token,session):
    #     session['profile'] = user_info
    #     session['token'] = token
        

        








    # @classmethod
    # def authorization(cls, app):
    #     google_oauth = AuthlibOAuth(app)
    #     google = google_oauth.register(
    #         name="google",
    #         client_id='257598232195-n003u8u8dks7e3qb7oimga3q7ud0vura.apps.googleusercontent.com',
    #         client_secret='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',
    #         access_token_url="https://accounts.google.com/o/oauth2/token",
    #         access_token_params=None,
    #         authorize_url="https://accounts.google.com/o/oauth2/auth",
    #         authorize_params=None,
    #         redirect_uri="http://127.0.0.1:5000/authorize",
    #         api_base_url="https://www.googleapis.com/oauth2/v1/",
    #         userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",  # This is only needed if using openId to fetch user info
    #         client_kwargs={"scope": "openid email profile"},
    #         jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
    #     )
    #     return google_oauth


    

