from authlib.integrations.flask_client import OAuth as AuthlibOAuth
from flask_oauthlib.client import OAuth as azure
from utils.functional_blocks.conversation_handler import DZConversationHandler
# from flask_oauthlib.client import OAuth as azure
import requests
from flask import url_for, redirect
from utils.authentication.authentication import DZAbstractAuthentication


class DZMicrosoftAuth(DZAbstractAuthentication):
    
    def __init__(self, cfg, app) -> None:
        app.config["SESSION_COOKIE_NAME"] = "microsoft-login-session"
        app.config["SESSION_PERMANENT"] = True
        self.azure_oauth=azure(app).remote_app(
            'microsoft',
            consumer_key=cfg.MICROSOFT_CUNSUMER_KEY,
            consumer_secret=cfg.MICROSOFT_CUNSUMER_SECRET,
            request_token_params={'scope': 'User.Read User.ReadBasic.All'},
            base_url='https://graph.microsoft.com/v1.0/',
            request_token_url=None,
            access_token_method='POST',
            access_token_url='https://login.microsoftonline.com/common/oauth2/v2.0/token',
            authorize_url='https://login.microsoftonline.com/common/oauth2/v2.0/authorize',
        )

    def login(self, **kwargs):
        redirect_uri = url_for('authorized', _external=True, _scheme='http')
        return self.azure_oauth.authorize(callback=redirect_uri)
    
    def logout(self, **kwargs):
        session = kwargs["session"]
        audit = kwargs["audit"]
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

    def authentication(self, **kwargs):
        session = kwargs["session"]
        audit = kwargs["audit"]
        user_management = kwargs["user_management"]
        try:
            response = self.azure_oauth.authorized_response()
            # self.app.logger.info(f"Microsoft Response: {response}")
            if response is None or 'error' in response:
                error_description = response.get('error_description', 'No additional details.')
                return f'Error during login: {error_description}'

            session['microsoft_token'] = (response['access_token'], '')
            session["authenticated"] = True
            token= session['microsoft_token']
            
            session.permanent=True

            user_info = self.azure_oauth.get('me')
            DZConversationHandler.process_user_details(user_info, token,session)
            username = user_info.data.get('userPrincipalName')
            firstname=user_info.data.get('givenName')
            lastname=user_info.data.get('surname')
            login_type = 'Microsoft'
            usr_info = user_info.raw_data
            session["profile"] = user_info.raw_data
            audit.handle_login(username, None, usr_info)
            if usr_info:
                user_management.create_user(username,firstname,lastname,login_type)
                audit.record_user_login(login_type, username)
            
            redirect_uri = url_for("chat", _external=True, _scheme='http')
            return redirect(redirect_uri)
        
        except Exception as e:
                username = user_info.data.get('userPrincipalName','unknown')
                audit.handle_login(username,None,usr_info)
                return f"Error: {str(e)}"
        









        
    # @classmethod
    # def authorization(cls, app):
    #     azure_oauth=azure(app)

    #     Azure = azure_oauth.remote_app(
    #         'microsoft',
    #         consumer_key='a3152aef-1a5c-468b-8173-4eaed394dcc3',
    #         consumer_secret='IFf8Q~He_C5DlLWK_Jw~kynHRpO-jCjb~9Wowb6T',
    #         request_token_params={'scope': 'User.Read User.ReadBasic.All'},
    #         base_url='https://graph.microsoft.com/v1.0/',
    #         request_token_url=None,
    #         access_token_method='POST',
    #         access_token_url='https://login.microsoftonline.com/common/oauth2/v2.0/token',
    #         authorize_url='https://login.microsoftonline.com/common/oauth2/v2.0/authorize',
    #     )

    #     return Azure