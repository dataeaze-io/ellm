from authlib.integrations.flask_client import OAuth as AuthlibOAuth
from flask_oauthlib.client import OAuth as azure
import os
from dotenv import load_dotenv

load_dotenv()
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')
GOOGLE_REDIRECT_URI = os.getenv('GOOGLE_REDIRECT_URI')


MICROSOFT_CUSTOMER_KEY = os.getenv('MICROSOFT_CUSTOMER_KEY')
MICROSOFT_SECRET = os.getenv('MICROSOFT_SECRET')




class GoogleAuth:
    @classmethod
    def authorization(cls, app):
        google_oauth = AuthlibOAuth(app)

        google = google_oauth.register(
            name="google",
            client_id=GOOGLE_CLIENT_ID,
            client_secret=GOOGLE_CLIENT_SECRET,
            access_token_url="https://accounts.google.com/o/oauth2/token",
            access_token_params=None,
            authorize_url="https://accounts.google.com/o/oauth2/auth",
            authorize_params=None,
            redirect_uri=GOOGLE_REDIRECT_URI,
            api_base_url="https://www.googleapis.com/oauth2/v1/",
            userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",  # This is only needed if using openId to fetch user info
            client_kwargs={"scope": "openid email profile"},
            jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
        )
        return google_oauth

class MicrosoftAuth:

    @classmethod
    def authorization(cls, app):
        azure_oauth=azure(app)

        Azure = azure_oauth.remote_app(
            'microsoft',
            consumer_key=MICROSOFT_CUSTOMER_KEY,
            consumer_secret=MICROSOFT_SECRET,
            request_token_params={'scope': 'User.Read User.ReadBasic.All'},
            base_url='https://graph.microsoft.com/v1.0/',
            request_token_url=None,
            access_token_method='POST',
            access_token_url='https://login.microsoftonline.com/common/oauth2/v2.0/token',
            authorize_url='https://login.microsoftonline.com/common/oauth2/v2.0/authorize',
        )

        return Azure

    

